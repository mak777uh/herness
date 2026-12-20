#!/usr/bin/env python
"""T-632 PILOT-TASK — multi-element closed-loop pilot on OUR OWN temp Tk window (560x220).

Own window: Label "Invoice export" (title), real tk.Button "Save", real tk.Button "Clear",
Checkbutton "Auto-export".  Save command: title -> "Export saved. Invoice 2026." -> "Export saved. Invoice 2027."
(on third use) and status label "Saved"; Clear empties status and resets title to "Invoice export".
Pipeline: DXGI dxcam capture (T-624 temp venv, numpy; full frames in memory only) -> tile diff 16 px
(av_shell_capture.tile_diff/coalesce_tiles) -> coalesce ROIs (full-width line bands for thin text rows,
text_line_roi) -> Tesseract (psm 6) on changed ROIs only -> PERSISTENT element state across frames with
STABLE eids (overlap IoU + text similarity; a label whose text changed 2026->2027 keeps the SAME eid as
'changed', not gone+new, if overlap is good and position/size didn't move too much; thresholds below) ->
events appeared/changed/gone/moved with eid -> terminal render/delta (av_screen_terminal) -> guarded OS
click on Save (own hwnd/pid/rect/title; SM_SWAPBUTTON quirk + activation click as T-631) -> OCR
verification of the expected change -> CONFIRMED / UNKNOWN / MISMATCH.

Pure-stdlib helpers (tested offline): text_similarity, iou_rect, identity_match / update_state, events diff,
precondition guard, verdict, timing helpers, ROI helpers.
"""
from __future__ import annotations

import argparse
import ctypes as C
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

SCHEMA = "agentview.shell-task.v1"
TITLE = "AV shell task"
T1 = "Invoice export"
T2 = "Export saved. Invoice 2026."
T3 = "Export saved. Invoice 2027."
STATUS = "Saved"
SAVE, CLEAR, CHECK = "Save", "Clear", "Auto-export"
WIN_W, WIN_H = 560, 220
BG, FG = "#f4f4f4", "#101010"
# identity thresholds (documented in docs/nexus/AV-SHELL-TASK-R0.md)
IOU_MIN = 0.30            # min IoU of old/new text-band rects to consider the same element
CENTER_SHIFT_MAX = 0.60   # max |centre shift| as a fraction of the larger height to still be the same element
SIZE_RATIO_MAX = 1.5      # max ratio (large/small) of heights to still be the same element
TEXT_SIMILAR_MIN = 0.25   # below this text similarity is treated as a new element
DEFAULT_TESS = Path(os.environ.get("TEMP", "")) / "dsh-t592-ocr" / "portable" / "tesseract.exe"


# =========================================================================== pure stdlib helpers
def levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = cur
    return prev[-1]


def norm_text(s: str) -> str:
    return " ".join(str(s or "").split()).strip().lower()


def text_similarity(a: str, b: str) -> float:
    """1 - levenshtein(normalised a, normalised b) / max(len), clamped to [0,1]."""
    x, y = norm_text(a), norm_text(b)
    if not x and not y:
        return 1.0
    if not x or not y:
        return 0.0
    return round(max(0.0, 1.0 - levenshtein(x, y) / max(len(x), len(y))), 4)


def iou_rect(a: list[float], b: list[float]) -> float:
    """IoU of [x,y,w,h] rects."""
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    if aw <= 0 or ah <= 0 or bw <= 0 or bh <= 0:
        return 0.0
    ix = max(ax, bx); iy = max(ay, by)
    ix2 = min(ax + aw, bx + bw); iy2 = min(ay + ah, by + bh)
    iw = max(0.0, ix2 - ix); ih = max(0.0, iy2 - iy)
    inter = iw * ih
    if inter <= 0:
        return 0.0
    union = aw * ah + bw * bh - inter
    return round(inter / union, 4) if union > 0 else 0.0


def center(rect: list[float]) -> tuple[float, float]:
    x, y, w, h = rect
    return (x + w / 2.0, y + h / 2.0)


def same_element(old: dict[str, Any], new: dict[str, Any], *, iou_min: float = IOU_MIN, shift_max: float = CENTER_SHIFT_MAX,
                 size_max: float = SIZE_RATIO_MAX, text_min: float = TEXT_SIMILAR_MIN) -> bool:
    """Identity criterion between a prior tracked element and a new observation:
      IoU(old.rect_px, new.rect_px) >= iou_min  AND
      |centre shift| <= shift_max * max(old.h, new.h)  AND
      height ratio <= size_max  AND
      (text_similarity(old.text, new.text) >= text_min  OR  IoU >= 0.5).
    Geometry is dominant: the same label whose text changed (2026->2027, or Invoice export -> Export saved.
    Invoice 2026.) keeps its eid as 'changed' when the text band stayed in place (IoU>=0.5).  When the
    geometry overlap is weak (IoU in [iou_min, 0.5)) the text similarity decides; a new label elsewhere
    (no IoU) gets a new eid."""
    oa, na = old.get("rect_px") or [0, 0, 0, 0], new.get("rect_px") or [0, 0, 0, 0]
    iou = iou_rect(oa, na)
    if iou < iou_min:
        return False
    co, cn = center(oa), center(na)
    hmax = max(oa[3], na[3], 1)
    if abs(co[0] - cn[0]) > shift_max * hmax or abs(co[1] - cn[1]) > shift_max * hmax:
        return False
    hs, hl = sorted((oa[3], na[3]))
    if hl / max(hs, 1) > size_max:
        return False
    if iou >= 0.5:
        return True
    return text_similarity(old.get("text", ""), new.get("text", "")) >= text_min


def update_state(prev: dict[str, Any] | None, observations: list[dict[str, Any]], *, frame: int, observed_rects: list[list[int]] | None = None) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Reduce one frame's observations (ROI OCR results [{rect, ocr_text, source?}]) into the persistent
    state and return (new_state, events).  Each state element: {eid, role, rect_px, text, source, conf}.
    Events: appeared / changed / gone / moved, each with eid (+ from/to fields).  Matching is greedy by
    best score (IoU + similarity); an observation not matched to an old element becomes a new eid
    (appeared); old elements not matched become gone.  IDs are never reused.

    ``observed_rects`` (optional): the ROIs that were actually re-read this frame (changed regions).
    Old elements fully outside these ROIs were not observed and therefore PERSIST untouched (no gone);
    old elements inside an observed ROI but not matched to any observation are gone."""
    prev = prev or {"seq": 0, "elements": {}, "next_id": 1}
    els = {k: dict(v) for k, v in prev.get("elements", {}).items()}
    old_ids = set(els.keys())
    next_id = int(prev.get("next_id", 1))
    obs = []
    for o in observations:
        t = " ".join(str(o.get("ocr_text") or o.get("text") or "").split())
        if not t:
            continue  # empty OCR is not an element observation
        obs.append({"rect_px": list(o.get("rect") or o.get("rect_px") or [0, 0, 0, 0]), "text": t, "conf": float(o.get("conf", 1.0))})
    cands = []
    for oid, o in els.items():
        for i, x in enumerate(obs):
            if same_element(o, x):
                iou = iou_rect(o["rect_px"], x["rect_px"])
                sc = iou + (text_similarity(o.get("text", ""), x["text"]) if iou < 0.5 else 1.0)
                cands.append((-sc, oid, i))
    cands.sort()
    used_o, used_x = set(), set()
    events: list[dict[str, Any]] = []
    for _, oid, i in cands:
        if oid in used_o or i in used_x:
            continue
        used_o.add(oid); used_x.add(i)
        o, x = els[oid], obs[i]
        if o["rect_px"] != x["rect_px"]:
            events.append({"type": "moved", "eid": oid, "from": list(o["rect_px"]), "to": list(x["rect_px"])})
            o["rect_px"] = list(x["rect_px"])
        if norm_text(o.get("text", "")) != norm_text(x["text"]):
            events.append({"type": "changed", "eid": oid, "from": o.get("text", ""), "to": x["text"]})
            o["text"] = x["text"]
    for i, x in enumerate(obs):
        if i not in used_x:
            eid = f"el-{next_id}"; next_id += 1
            els[eid] = {"eid": eid, "role": "text", "rect_px": list(x["rect_px"]), "text": x["text"], "source": "ocr", "conf": x["conf"]}
            events.append({"type": "appeared", "eid": eid, "rect": list(x["rect_px"]), "text": x["text"]})
    # gone: only old elements inside an observed ROI that were not matched
    for oid in list(old_ids):
        if oid in used_o or oid not in els:
            continue
        if observed_rects is None:
            inside = True
        else:
            er = els[oid]["rect_px"]
            cx, cy = center(er)
            # gone only when the element's centre lies inside an observed (re-read) ROI; a band that merely
            # touches the element's edge (full-width title band vs button row) does not count as observing it
            inside = any(rr[0] <= cx <= rr[0] + rr[2] and rr[1] <= cy <= rr[1] + rr[3] for rr in observed_rects)
        if inside:
            events.append({"type": "gone", "eid": oid, "text": els[oid].get("text", "")})
            del els[oid]
    return {"seq": int(prev.get("seq", 0)) + 1, "elements": els, "next_id": next_id}, events


def render_state(state: dict[str, Any]) -> str:
    from tools import av_screen_terminal as term  # noqa: E402
    st = {"rev": max(1, int(state.get("seq", 1))), "elements": {k: dict(v) for k, v in state.get("elements", {}).items()}, "cursor": "-", "focus": "-", "opaque_count": 0, "simulated": True}
    for k, e in st["elements"].items():
        e["source"] = "ocr_simulated"; e.setdefault("conf", 1.0)
    return term.render_screen(st)


def render_delta(prev: dict[str, Any] | None, new: dict[str, Any]) -> str:
    from tools import av_screen_terminal as term  # noqa: E402
    if prev is None:
        return render_state(new)
    def mk(s):
        st = {"rev": max(1, int(s.get("seq", 1))), "elements": {k: dict(v) for k, v in s.get("elements", {}).items()}, "cursor": "-", "focus": "-", "opaque_count": 0, "simulated": True}
        for k, e in st["elements"].items():
            e["source"] = "ocr_simulated"; e.setdefault("conf", 1.0)
        return st
    return term.render_delta(mk(prev), mk(new))


def ocr_matches(text: str, expected: str) -> bool:
    return norm_text(expected) in norm_text(text)


def choose_verdict(before_text: str, after_text: str, expected: str, *, refused: bool = False, unchanged: bool | None = None) -> dict[str, Any]:
    if refused:
        return {"verdict": "UNKNOWN", "reason": "refused: precondition failed", "confirmed": False}
    if ocr_matches(after_text, expected):
        return {"verdict": "CONFIRMED", "reason": "after observation contains expected text", "confirmed": True}
    if unchanged is True or before_text == after_text:
        return {"verdict": "UNKNOWN", "reason": "refuted: no observed change (after == before)", "confirmed": False}
    return {"verdict": "MISMATCH", "reason": "changed but expected text not observed", "confirmed": False}


def check_preconditions(win: dict[str, Any], expected: dict[str, Any], *, now_ms: float | None = None) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    if not win:
        return False, ["no window observation"]
    if not win.get("alive", False):
        reasons.append("window not alive")
    if not win.get("visible", False):
        reasons.append("window not visible")
    if win.get("hwnd") in (None, 0, ""):
        reasons.append("no hwnd")
    for k in ("pid", "hwnd", "x", "y", "w", "h", "title"):
        if k in expected and k != "title" and win.get(k) != expected.get(k):
            reasons.append(f"{k} changed ({win.get(k)} != {expected.get(k)})")
    if "title" in expected and win.get("title") is not None and win.get("title") != expected.get("title"):
        reasons.append("title changed")
    if win.get("max_age_ms") is not None and win.get("sampled_ms") is not None and now_ms is not None and now_ms - win["sampled_ms"] > win["max_age_ms"]:
        reasons.append("observation stale")
    return (len(reasons) == 0), reasons


def time_to_first_change(frame_times_ms: list[float], changed_flags: list[bool], action_ms: float) -> float | None:
    for ts, ch in zip(frame_times_ms, changed_flags):
        if ts >= action_ms and ch:
            return round(ts - action_ms, 2)
    return None


def merge_neighbor_rois(rects: list[list[int]], gap: int = 2) -> list[list[int]]:
    cur = [list(r) for r in rects]
    changed = True
    while changed:
        changed = False
        out: list[list[int]] = []
        while cur:
            a = cur.pop(0)
            j = 0
            while j < len(cur):
                b = cur[j]
                if not (a[0] + a[2] + gap < b[0] or b[0] + b[2] + gap < a[0] or a[1] + a[3] + gap < b[1] or b[1] + b[3] + gap < a[1]):
                    x0 = min(a[0], b[0]); y0 = min(a[1], b[1]); x1 = max(a[0] + a[2], b[0] + b[2]); y1 = max(a[1] + a[3], b[1] + b[3])
                    a = [x0, y0, x1 - x0, y1 - y0]; cur.pop(j); j = 0; changed = True
                else:
                    j += 1
            out.append(a)
        cur = out
    return sorted(cur, key=lambda r: (r[1], r[0]))


def rois_for_tiles(cd: list[Any], tile: int, w: int, h: int, margin: int) -> list[list[int]]:
    """Changed coalesced tiles -> ROI rects: thin text rows (h<=48) become full-width line bands (y±margin)."""
    rects = []
    for c in cd:
        if isinstance(c, dict):
            cx, cy, cw, chh = int(c["x"]), int(c["y"]), int(c["w"]), int(c["h"])
        else:
            cx, cy, cw, chh = int(c[0]) * tile, int(c[1]) * tile, tile, tile
        if chh <= 48:
            rects.append([0, max(0, cy - margin), w, min(h, cy + chh + margin) - max(0, cy - margin)])
        else:
            rects.append([max(0, cx - margin), max(0, cy - margin), min(w - max(0, cx - margin), cw + 2 * margin), min(h - max(0, cy - margin), chh + 2 * margin)])
    return merge_neighbor_rois(rects, gap=2)


# =========================================================================== Win32 (live)
u32 = C.WinDLL("user32", use_last_error=True) if sys.platform.startswith("win") else None


class _MOUSEINPUT(C.Structure):
    _fields_ = [("dx", C.c_long), ("dy", C.c_long), ("mouseData", C.c_uint32), ("dwFlags", C.c_uint32), ("time", C.c_uint32), ("dwExtraInfo", C.c_void_p)]
class _KEYBDINPUT(C.Structure):
    _fields_ = [("wVk", C.c_uint16), ("wScan", C.c_uint16), ("dwFlags", C.c_uint32), ("time", C.c_uint32), ("dwExtraInfo", C.c_void_p)]
class _HARDWAREINPUT(C.Structure):
    _fields_ = [("uMsg", C.c_uint32), ("wParamL", C.c_uint16), ("wParamH", C.c_uint16)]
class _UNION(C.Union):
    _fields_ = [("mi", _MOUSEINPUT), ("ki", _KEYBDINPUT), ("hi", _HARDWAREINPUT)]
class _INPUT(C.Structure):
    _fields_ = [("type", C.c_uint32), ("u", _UNION)]

if u32 is not None:
    u32.IsWindow.argtypes = [C.c_void_p]; u32.IsWindow.restype = C.c_int
    u32.IsWindowVisible.argtypes = [C.c_void_p]; u32.IsWindowVisible.restype = C.c_int
    u32.GetWindowRect.argtypes = [C.c_void_p, C.POINTER(C.c_long * 4)]; u32.GetWindowRect.restype = C.c_int
    u32.GetWindowThreadProcessId.argtypes = [C.c_void_p, C.POINTER(C.c_uint32)]; u32.GetWindowThreadProcessId.restype = C.c_uint32
    u32.SetCursorPos.argtypes = [C.c_int, C.c_int]; u32.SetCursorPos.restype = C.c_int
    u32.GetCursorPos.argtypes = [C.POINTER(C.c_long * 2)]; u32.GetCursorPos.restype = C.c_int
    u32.SendInput.argtypes = [C.c_uint32, C.POINTER(_INPUT), C.c_int]; u32.SendInput.restype = C.c_uint32
    u32.GetSystemMetrics.argtypes = [C.c_int]; u32.GetSystemMetrics.restype = C.c_int
    u32.GetParent.argtypes = [C.c_void_p]; u32.GetParent.restype = C.c_void_p


def win_observation(hwnd: int, *, title: str | None = None, max_age_ms: float | None = None) -> dict[str, Any]:
    sampled = time.perf_counter() * 1000.0
    r = (C.c_long * 4)()
    alive = bool(u32.IsWindow(C.c_void_p(hwnd)))
    visible = bool(u32.IsWindowVisible(C.c_void_p(hwnd)))
    pid = C.c_uint32(0)
    if alive:
        u32.GetWindowThreadProcessId(C.c_void_p(hwnd), C.byref(pid))
    ok = bool(alive and u32.GetWindowRect(C.c_void_p(hwnd), C.byref(r)))
    x, y, w, h = (int(r[0]), int(r[1]), int(r[2] - r[0]), int(r[3] - r[1])) if ok else (0, 0, 0, 0)
    return {"hwnd": hwnd, "pid": int(pid.value), "x": x, "y": y, "w": w, "h": h, "visible": visible, "alive": alive, "title": title, "sampled_ms": sampled, "max_age_ms": max_age_ms}


def mouse_buttons_swapped() -> bool:
    try:
        return bool(u32.GetSystemMetrics(23))
    except Exception:
        return False


def dispatch_click(x: int, y: int, *, swapped: bool | None = None) -> dict[str, Any]:
    """Real system click at screen (x,y): SetCursorPos + SendInput primary down/up; honours SM_SWAPBUTTON
    (host quirk: buttons swapped -> RIGHTDOWN/RIGHTUP make Tk see logical left button 1)."""
    if swapped is None:
        swapped = mouse_buttons_swapped()
    t0 = time.perf_counter_ns()
    moved = u32.SetCursorPos(int(x), int(y))
    p = (C.c_long * 2)(); u32.GetCursorPos(C.byref(p)); actual = (int(p[0]), int(p[1]))
    down_flag, up_flag = (0x0008, 0x0010) if swapped else (0x0002, 0x0004)
    def send(flag):
        inp = _INPUT(type=0, u=_UNION(mi=_MOUSEINPUT(0, 0, 0, flag, 0, None)))
        return int(u32.SendInput(1, C.byref(inp), C.sizeof(_INPUT)))
    n1 = send(down_flag); time.sleep(0.03); n2 = send(up_flag)
    ms = (time.perf_counter_ns() - t0) / 1e6
    return {"ms": round(ms, 3), "cursor": list(actual), "sent_down": n1, "sent_up": n2, "swapped_buttons": bool(swapped), "flags": {"down": down_flag, "up": up_flag}, "cursor_moved": int(moved)}


# =========================================================================== live child
def _child(args: argparse.Namespace) -> int:
    import tkinter as tk
    import numpy as np  # type: ignore
    import dxcam  # type: ignore
    from PIL import Image
    from tools import av_shell_capture as cap  # noqa: E402
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    root = tk.Tk()
    root.title(TITLE)
    root.geometry(f"{WIN_W}x{WIN_H}+80+80")
    root.resizable(False, False); root.configure(bg=BG)
    st = {"hits": 0, "save": 0, "clear": 0, "check": 0}
    lbl = tk.Label(root, text=T1, bg=BG, fg=FG, font=("Segoe UI", 11)); lbl.place(x=20, y=20)
    status = tk.Label(root, text="", bg=BG, fg="#0a6b0a", font=("Segoe UI", 11)); status.place(x=130, y=70)
    def on_save():
        st["hits"] += 1; st["save"] += 1
        n = st["save"]
        lbl.configure(text=T2 if n == 1 else T3)
        status.configure(text=STATUS)
    def on_clear():
        st["hits"] += 1; st["clear"] += 1
        lbl.configure(text=T1); status.configure(text="")
    def on_check():
        st["hits"] += 1; st["check"] += 1
        status.configure(text="Auto-export: on" if var.get() else "")
    var = tk.BooleanVar(value=False)
    btn = tk.Button(root, text=SAVE, bg="#e1e1e1", fg=FG, font=("Segoe UI", 11), relief="raised", bd=1, activebackground="#d0d0d0", command=on_save); btn.place(x=20, y=56, width=64, height=30)
    btn2 = tk.Button(root, text=CLEAR, bg="#e1e1e1", fg=FG, font=("Segoe UI", 11), relief="raised", bd=1, activebackground="#d0d0d0", command=on_clear); btn2.place(x=100, y=56, width=64, height=30)
    chk = tk.Checkbutton(root, text=CHECK, variable=var, bg=BG, fg=FG, activebackground=BG, selectcolor="#ffffff", font=("Segoe UI", 11), command=on_check); chk.place(x=20, y=100)
    root.update_idletasks(); root.deiconify()
    for _ in range(8):
        root.update_idletasks(); root.update(); time.sleep(0.03)
    time.sleep(0.2); root.update()
    hwnd = int(root.winfo_id()); pid = os.getpid()
    top = int(u32.GetParent(C.c_void_p(hwnd)) or hwnd)
    x0, y0 = root.winfo_rootx(), root.winfo_rooty(); w, h = root.winfo_width(), root.winfo_height()
    region = [x0, y0, x0 + w, y0 + h]
    def bbox(b):
        return [b.winfo_x(), b.winfo_y(), b.winfo_width(), b.winfo_height()]
    save_box, clear_box, chk_box, stat_box = bbox(btn), bbox(btn2), bbox(chk), bbox(status)
    report: dict[str, Any] = {"schema": SCHEMA, "title": TITLE, "hwnd": hwnd, "top_hwnd": top, "pid": pid, "region": region, "win": [w, h],
                              "boxes": {"title": bbox(lbl), "status": stat_box, "save": save_box, "clear": clear_box, "check": chk_box},
                              "allowlist": {"pid": pid, "hwnd": top}, "frames": [], "ocr_pngs": [], "full_frames_saved": False, "trace": []}
    obs0 = win_observation(top, title=TITLE, max_age_ms=8000)
    expected = {"pid": obs0["pid"], "hwnd": obs0["hwnd"], "x": obs0["x"], "y": obs0["y"], "w": obs0["w"], "h": obs0["h"], "title": TITLE}
    cam = dxcam.create(output_idx=0, processor_backend="numpy")
    def grab():
        f = cam.grab(region=(region[0], region[1], region[2], region[3]), new_frame_only=True)
        return None if f is None else np.ascontiguousarray(np.asarray(f)[:, :, :3].astype("uint8", copy=False)).tobytes()
    def present():
        root.wm_attributes("-topmost", 1); root.update(); time.sleep(0.05); root.wm_attributes("-topmost", 0); root.update(); time.sleep(0.12); root.update()
    tess = args.tesseract or str(DEFAULT_TESS)
    env_tess = dict(os.environ, TESSDATA_PREFIX=str(Path(tess).parent / "tessdata"))
    def ocr_rects(rgb: bytes, rects: list[list[int]], tag: str, *, psm: str | None = None) -> list[dict[str, Any]]:
        outr = []
        stride = w * 3
        for k, rect in enumerate(rects):
            rx, ry, rw, rh = rect
            crop = b"".join(rgb[(ry + dy) * stride + rx * 3:(ry + dy) * stride + (rx + rw) * 3] for dy in range(rh))
            png = str(out / f"roi_{tag}_{k}.png")
            Image.frombytes("RGB", (rw, rh), crop).save(png)
            report["ocr_pngs"].append(png)
            t = time.perf_counter_ns()
            proc = subprocess.run([tess, png, "stdout", "-l", "eng", "--oem", "3", "--psm", psm or args.ocr_psm], capture_output=True, timeout=90, env=env_tess, stdin=subprocess.DEVNULL)
            ms = (time.perf_counter_ns() - t) / 1e6
            outr.append({"rect": list(rect), "ocr_text": proc.stdout.decode("utf-8", "replace").strip(), "ms": round(ms, 2)})
        return outr
    def snapshot(tag: str) -> dict[str, Any]:
        """Fresh stable frame + OCR of the whole window line bands (initial full scan)."""
        present()
        f = None
        for _ in range(12):
            root.update_idletasks(); root.update(); f = grab()
            if f is not None: break
            time.sleep(0.1)
        if f is None: return {"rgb": None, "rois": [], "ts": time.perf_counter() * 1000.0}
        # ROI = full window (whole-window psm 6 gives the lines); + check region separate
        rois = ocr_rects(f, [[0, 0, w, h]], tag, psm=args.ocr_psm)
        return {"rgb": f, "rois": rois, "ts": time.perf_counter() * 1000.0}
    # ---------- phase 1: initial full scan (whole-window frame, OCR of three known line bands: title,
    # buttons row, checkbox row — these give the initial element set with separate rects per band)
    t_scan0 = time.perf_counter_ns()
    present()
    f_init = None
    for _ in range(12):
        root.update_idletasks(); root.update(); f_init = grab()
        if f_init is not None: break
        time.sleep(0.1)
    if f_init is None:
        report["verdict"] = {"verdict": "UNKNOWN", "reason": "no initial frame from DXGI", "confirmed": False}
        Path(out / "task-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"); print(json.dumps(report["verdict"])); return 0
    init_rois = ocr_rects(f_init, [[0, 0, w, 52], [0, 52, w, 48], [0, 100, w, 44]], "initial", psm=args.ocr_psm)
    snap0 = {"rgb": f_init, "rois": init_rois, "ts": time.perf_counter() * 1000.0}
    scan_ms = round((time.perf_counter_ns() - t_scan0) / 1e6, 2)
    if snap0["rgb"] is None:
        report["verdict"] = {"verdict": "UNKNOWN", "reason": "no initial frame from DXGI", "confirmed": False}
        Path(out / "task-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"); print(json.dumps(report["verdict"])); return 0
    prev_rgb = snap0["rgb"]
    state, evs = update_state(None, snap0["rois"], frame=0)
    report["initial"] = {"scan_ms": scan_ms, "rois": snap0["rois"], "events": evs, "state": state}
    report["trace"].append({"phase": "initial", "frame": 0, "events": evs, "rois": snap0["rois"]})
    # the title line and whole window OCR text
    init_texts = " ".join(r["ocr_text"] for r in snap0["rois"])
    report["initial_text"] = init_texts
    # ---------- phase 2: guarded click on Save (known geometry)
    win0 = win_observation(top, title=TITLE, max_age_ms=8000)
    ok, reasons = check_preconditions(win0, expected)
    report["precondition"] = {"ok": ok, "reasons": reasons, "window": win0, "expected": expected}
    btn_x, btn_y = x0 + save_box[0] + save_box[2] // 2, y0 + save_box[1] + save_box[3] // 2
    report["click_xy"] = [btn_x, btn_y]
    if not ok:
        report["verdict"] = {"verdict": "UNKNOWN", "reason": "refused: " + "; ".join(reasons), "confirmed": False}
        Path(out / "task-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"); print(json.dumps(report["verdict"])); return 0
    # activation click lands on the window's title text (our own label, not a button) so it cannot trigger Save
    act_x, act_y = x0 + 60, y0 + 30
    act = dispatch_click(act_x, act_y); root.update(); time.sleep(0.12); root.update()
    win1 = win_observation(top, title=TITLE, max_age_ms=8000)
    ok2, reasons2 = check_preconditions(win1, expected)
    report["precondition_before_action"] = {"ok": ok2, "reasons": reasons2}
    if not ok2:
        report["verdict"] = {"verdict": "UNKNOWN", "reason": "refused: " + "; ".join(reasons2), "confirmed": False}
        Path(out / "task-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"); print(json.dumps(report["verdict"])); return 0
    action_ts = time.perf_counter() * 1000.0
    disp = dispatch_click(btn_x, btn_y); action_done = time.perf_counter() * 1000.0
    report["action"] = {"type": "system_click", "screen_xy": [btn_x, btn_y], "activation_click_ms": act["ms"], "dispatch_ms": disp["ms"], "cursor": disp["cursor"], "sent_down": disp["sent_down"], "sent_up": disp["sent_up"], "swapped_buttons": disp["swapped_buttons"]}
    # ---------- phase 3: observe frames after the click
    frame_times: list[float] = [action_ts]; changed_flags: list[bool] = [False]
    n = args.frames; after_rois: list[dict[str, Any]] = []
    per_frame = []
    first_change = None
    for i in range(1, n + 1):
        root.update_idletasks(); root.update(); time.sleep(args.interval); root.update()
        fr = grab(); ts = time.perf_counter() * 1000.0
        if fr is None:
            per_frame.append({"frame": i, "changed": False, "rois": []}); frame_times.append(ts); changed_flags.append(False); continue
        changed = cap.tile_diff(prev_rgb, fr, w, h, args.tile)
        cd = cap.coalesce_tiles(changed, w, h, gap=1) if changed else []
        rois: list[dict[str, Any]] = []
        t_frame0 = time.perf_counter_ns()
        if changed:
            if first_change is None:
                first_change = round(ts - action_ts, 2)
            rects = rois_for_tiles(cd, args.tile, w, h, args.margin)
            rois = ocr_rects(fr, rects, f"after_{i}")
            after_rois.append({"frame": i, "rois": rois})
            prev_state = state
            state, evs = update_state(state, rois, frame=i, observed_rects=rects)
            report["trace"].append({"phase": "after", "frame": i, "events": evs, "rois": rois, "delta": render_delta(prev_state, state)})
        prev_rgb = fr
        frame_times.append(ts); changed_flags.append(bool(changed))
        per_frame.append({"frame": i, "changed": bool(changed), "changed_tiles": cd, "rois": rois, "frame_latency_ms": round((time.perf_counter_ns() - t_frame0) / 1e6, 2)})
    after_text = " ".join(r["ocr_text"] for fr in after_rois for r in fr["rois"])
    unchanged = first_change is None
    verdict = choose_verdict(init_texts, after_text, T2, unchanged=unchanged)
    report["frames"] = per_frame
    report["after_rois"] = after_rois
    report["after_text"] = after_text
    report["t_first_changed_frame_ms"] = first_change
    report["tk_state"] = dict(st)
    report["widget_after"] = {"label": lbl.cget("text"), "status": status.cget("text"), "check": bool(var.get())}
    report["verdict"] = verdict
    report["final_state"] = state
    report["terminal_screen"] = render_state(state)
    report["event_counts"] = {t: sum(1 for tr in report["trace"] for e in tr["events"] if e["type"] == t) for t in ("appeared", "changed", "gone", "moved")}
    report["total_after_action_ms"] = round((time.perf_counter() * 1000.0) - action_ts, 2)
    report["ocr_ms_list"] = [r["ms"] for r in snap0["rois"]] + [r["ms"] for fr in after_rois for r in fr["rois"]]
    report["action_to_done_ms"] = round(action_done - action_ts, 2)
    report["frame_times_ms"] = frame_times
    report["changed_flags"] = changed_flags
    Path(out / "task-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    with open(out / "events.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for tr in report["trace"]:
            fh.write(json.dumps({"phase": tr["phase"], "frame": tr["frame"], "events": tr.get("events", []), "rois": tr.get("rois", [])}, ensure_ascii=False) + "\n")
    print(json.dumps({"verdict": verdict, "dispatch_ms": disp["ms"], "t_first_changed_frame_ms": first_change, "scan_ms": scan_ms, "after_text": after_text, "tk_state": st, "event_counts": report["event_counts"], "ocr_ms_list": report["ocr_ms_list"]}, ensure_ascii=False))
    try: root.destroy()
    except Exception: pass
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-632 PILOT-TASK: multi-element closed-loop pilot on own Tk window")
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames", type=int, default=5)
    ap.add_argument("--interval", type=float, default=0.15)
    ap.add_argument("--tile", type=int, default=16)
    ap.add_argument("--margin", type=int, default=10)
    ap.add_argument("--ocr-psm", default="6")
    ap.add_argument("--tesseract", default=None)
    ap.add_argument("--child", action="store_true")
    a = ap.parse_args(argv)
    if a.child:
        return _child(a)
    proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--child", "--out", a.out, "--frames", str(a.frames), "--interval", str(a.interval), "--tile", str(a.tile), "--margin", str(a.margin), "--ocr-psm", a.ocr_psm] + (["--tesseract", a.tesseract] if a.tesseract else []),
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=max(240, a.frames * 5 + 150))
    sys.stdout.write(proc.stdout or "")
    if proc.stderr:
        sys.stderr.write(proc.stderr[-2000:])
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
