#!/usr/bin/env python
"""T-657 OCCLUSION-WIRE — T-654 click-by-OCR-text loop made occlusion-aware (policy from T-656).

What was missing in v1: all OCR reads and the click anchor came from DXGI region pixels, which
include whatever window overlaps ours. Under occlusion v1 could read foreign text as button labels
and SendInput-click THROUGH an occluder onto the wrong window.

This variant adds three guards, all measured live on own windows only:

  1. occluder scan — EnumWindows visible top-level rects intersecting the target rect (foreign
     windows contribute rectangles only, never pixels) + WindowFromPoint classification at band
     sample points; visible_fraction feeds the capture policy.
  2. anchor safety — before dispatch, GetAncestor(GA_ROOT) of WindowFromPoint(anchor screen point)
     must be the target top-level hwnd; otherwise REFUSE (verdict UNKNOWN, reason
     anchor-occluded, zero clicks sent). Re-checked after the activation click.
  3. capture policy — visible_fraction == 1.0 → DXGI fast path identical to v1; occluded →
     PrintWindow(PW_RENDERFULLCONTENT) per-hwnd clip for initial title/buttons OCR and for
     after-change ROI OCR (verdict text), DXGI still only for tile-diff frames; PrintWindow
     failure → honest dxgi_fallback flag, never silent.

Live demo (--decoy): own Tk 560x220 target + own decoy Toplevel covering the Clear button:
  --text Clear  → refused anchor-occluded, 0 clicks
  --text Save   → CONFIRMED via PrintWindow reads (decoy text never enters OCR)
  --decoy none  → normal DXGI fast path, CONFIRMED

CLI (live runs need the T-624 dxcam venv python):
  python -B tools/av_click_text_v2.py --text Save --out <dir> [--decoy auto|none]
      [--expect "Export saved. Invoice 2026."] [--frames 4]
Pure stdlib helpers are import-safe without Tk/dxcam/PIL.
"""
from __future__ import annotations

import argparse
import ctypes as C
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

from tools import av_click_text as v1  # noqa: E402
from tools import av_occlusion as oc  # noqa: E402
from tools import av_shell_task as st  # noqa: E402

SCHEMA = "agentview.click-text-occl.v1"
TITLE = "AV shell task occl"
WIN_W, WIN_H = 560, 220
BTN_BAND = list(v1.BTN_BAND)
TITLE_BAND = list(v1.TITLE_BAND)
DEFAULT_TESS = st.DEFAULT_TESS


# =========================================================================== pure helpers
class _POINT(C.Structure):
    _fields_ = [("x", C.c_long), ("y", C.c_long)]


def choose_capture(visible: float, clip_ok: bool = True) -> dict[str, Any]:
    """Map (visible_fraction, clip availability) to the capture plan for state reads/verdicts."""
    if visible >= 1.0:
        return {"state_reads": "dxgi", "verdict_reads": "dxgi", "diff": "dxgi", "clip_for_state": False,
                "reason": "no occlusion detected"}
    if clip_ok:
        return {"state_reads": "printwindow_clip", "verdict_reads": "printwindow_clip", "diff": "dxgi",
                "clip_for_state": True,
                "reason": "occluded: per-hwnd clipped capture excludes the occluder for reads/verdicts"}
    return {"state_reads": "dxgi", "verdict_reads": "dxgi", "diff": "dxgi", "clip_for_state": False,
            "dxgi_fallback": True,
            "reason": "occluded and no per-hwnd clip: DXGI content may contain the occluder"}


def anchor_owner_class(point_hwnd: int, target_top_hwnd: int, root_of=None) -> str:
    """'target' when the window under the point belongs to the target top-level (itself or a
    descendant), else 'other'/'none'. `root_of` injectable for pure tests."""
    if not point_hwnd:
        return "none"
    if point_hwnd == target_top_hwnd:
        return "target"
    root_of = root_of or _ga_root
    cur = point_hwnd
    for _ in range(16):
        try:
            root = int(root_of(cur) or 0)
        except Exception:
            return "other"
        if root == target_top_hwnd:
            return "target"
        if not root or root == cur:
            return "other"
        cur = root
    return "other"


def filter_occluders(windows: list[dict[str, Any]], target_rect: list[int],
                     exclude_hwnds: set[int], own_pid: int | None = None) -> list[dict[str, Any]]:
    """Visible top-level rects intersecting the target rect, minus excluded hwnds.
    Foreign windows contribute RECTANGLES only — never pixels."""
    out = []
    for w in windows:
        if not w.get("visible", True):
            continue
        if int(w.get("hwnd", 0)) in exclude_hwnds:
            continue
        r = w.get("rect")
        if not (isinstance(r, (list, tuple)) and len(r) == 4):
            continue
        if oc.rect_intersects(target_rect, list(r)):
            out.append({"hwnd": int(w["hwnd"]), "rect": list(r), "pid": w.get("pid"),
                        "own": own_pid is not None and w.get("pid") == own_pid,
                        "cls": w.get("cls", "")})
    return out


# =========================================================================== Win32 helpers (live only)
def _u32():
    from tools import av_shell_action as A  # noqa: E402
    return A.u32, A.C


def _ga_root(hwnd: int) -> int:
    u32, C_ = _u32()
    if u32 is None:
        return 0
    if u32.GetAncestor.argtypes is None:
        u32.GetAncestor.argtypes = [C_.c_void_p, C_.c_uint]
        u32.GetAncestor.restype = C_.c_void_p
    return int(u32.GetAncestor(C_.c_void_p(hwnd), 2) or 0)  # GA_ROOT


def _window_from_point(sx: int, sy: int) -> int:
    u32, C_ = _u32()
    if u32.WindowFromPoint.argtypes is None:
        u32.WindowFromPoint.argtypes = [_POINT]
        u32.WindowFromPoint.restype = C_.c_void_p
    return int(u32.WindowFromPoint(_POINT(sx, sy)) or 0)


def _enum_top_windows() -> list[dict[str, Any]]:
    """Visible top-level windows: hwnd + screen rect [x,y,w,h] + pid + class. Rects only."""
    u32, C_ = _u32()
    # argtypes for IsWindowVisible/GetWindowRect/GetWindowThreadProcessId are already set by
    # av_shell_action at import (c_long*4 rect, c_uint32 pid) — reuse them, do NOT override.
    if u32.GetClassNameW.argtypes is None:
        u32.GetClassNameW.argtypes = [C_.c_void_p, C_.c_wchar_p, C_.c_int]
        u32.GetClassNameW.restype = C_.c_int
    if getattr(u32, "GetWindowLongPtrW", None) is not None and u32.GetWindowLongPtrW.argtypes is None:
        u32.GetWindowLongPtrW.argtypes = [C_.c_void_p, C_.c_int]
        u32.GetWindowLongPtrW.restype = C_.c_longlong
    out: list[dict[str, Any]] = []
    WNDENUM = C_.WINFUNCTYPE(C_.c_int, C_.c_void_p, C_.c_void_p)
    RECT4 = C_.c_long * 4

    @WNDENUM
    def cb(hwnd, _lp):
        try:
            if not u32.IsWindowVisible(hwnd):
                return 1
            rect = RECT4()
            if not u32.GetWindowRect(hwnd, C_.byref(rect)):
                return 1
            pid = C_.c_uint32(0)
            u32.GetWindowThreadProcessId(hwnd, C_.byref(pid))
            buf = C_.create_unicode_buffer(256)
            u32.GetClassNameW(hwnd, buf, 256)
            try:
                exstyle = int(u32.GetWindowLongPtrW(hwnd, -20) or 0) & 0xFFFFFFFF  # GWL_EXSTYLE
            except Exception:
                exstyle = 0
            x, y = int(rect[0]), int(rect[1])
            w, h = int(rect[2] - rect[0]), int(rect[3] - rect[1])
            if w <= 0 or h <= 0:
                return 1
            out.append({"hwnd": int(hwnd), "rect": [x, y, w, h],
                        "pid": int(pid.value), "cls": buf.value, "exstyle": exstyle})
        except Exception:
            pass
        return 1

    u32.EnumWindows(cb, 0)
    return out


# Top-level classes that are shell/desktop surfaces, never real occluders of a foreground window.
SHELL_DENYLIST = {"Progman", "WorkerW", "Shell_TrayWnd", "Windows.UI.Core.CoreWindow",
                  "NotifyIconOverflowWindow"}


def occlusion_scan(target_rect: list[int], target_top_hwnd: int, own_pid: int,
                   sample_points: dict[str, tuple[int, int]]) -> dict[str, Any]:
    """Live scan: enumerate top-level windows in Z-order (top first), keep only windows ABOVE the
    target that intersect its rect (a window below cannot occlude), minus shell surfaces.
    Foreign windows contribute rectangles only — never pixels."""
    wins = _enum_top_windows()
    idx = next((i for i, w in enumerate(wins) if int(w.get("hwnd", 0)) == target_top_hwnd), None)
    above = wins[:idx] if idx is not None else wins
    # WS_EX_TRANSPARENT (0x20): hit-test transparent — cannot own a click (WFP skips it) and on
    # this desktop such overlays (e.g. CEF-OSC-WIDGET) paint nothing over the target. Residual
    # risk: a transparent+layered window COULD still paint pixels; documented limitation.
    hit_test_transparent = [w for w in above if int(w.get("exstyle", 0)) & 0x20]
    candidates = [w for w in above
                  if w.get("cls", "") not in SHELL_DENYLIST and not (int(w.get("exstyle", 0)) & 0x20)]
    excluded_shell = len(above) - len(candidates) - len(hit_test_transparent)
    occluders = filter_occluders(candidates, target_rect, {target_top_hwnd}, own_pid=own_pid)
    vis = oc.visible_fraction(target_rect, [o["rect"] for o in occluders])
    pts = {}
    for name, (sx, sy) in sample_points.items():
        h = _window_from_point(sx, sy)
        pts[name] = {"hwnd": h, "owner": anchor_owner_class(h, target_top_hwnd)}
    return {"occluders": occluders, "visible_fraction": vis,
            "intersects": bool(occluders), "point_classes": pts,
            "enum_count": len(wins), "z_index": idx,
            "windows_above_target": len(above), "shell_denied": excluded_shell,
            "hit_test_transparent_above": len(hit_test_transparent)}


# =========================================================================== capture + OCR helpers
def _crop_rgb_png(rgb: bytes, stride_w: int, rect: list[int], path: str) -> str:
    from PIL import Image  # type: ignore
    rx, ry, rw, rh = rect
    stride = stride_w * 3
    crop = b"".join(rgb[(ry + dy) * stride + rx * 3:(ry + dy) * stride + (rx + rw) * 3] for dy in range(rh))
    Image.frombytes("RGB", (rw, rh), crop).save(path)
    return path


def _ocr_band(rgb: bytes, w: int, rect: list[int], tag: str, out_dir: Path,
              tess: str, env: dict[str, str], tsv: bool = False) -> tuple[Any, float]:
    """OCR one band crop from a full-window RGB frame (window coords). Returns (text|words, ms)."""
    png = _crop_rgb_png(rgb, w, rect, str(out_dir / f"{tag}.png"))
    t0 = time.perf_counter_ns()
    if tsv:
        words = v1.parse_tsv_words(v1._tess_tsv(tess, png, env))
    else:
        words = v1._tess_txt(tess, png, env)[0]
    return words, (time.perf_counter_ns() - t0) / 1e6


def _make_decoy(x0: int, y0: int):
    """Own decoy Toplevel covering the Clear button area (window x 90..220, y 48..118)."""
    import tkinter as tk
    decoy = tk.Toplevel()
    decoy.title("AV decoy occl")
    decoy.configure(bg="#1b1b1b")
    tk.Label(decoy, text="DECOY BLOCK", bg="#1b1b1b", fg="#ffd400",
             font=("Segoe UI", 14, "bold")).pack(fill="both", expand=True)
    decoy.geometry("130x70+%d+%d" % (x0 + 90, y0 + 48))
    decoy.update_idletasks(); decoy.deiconify(); decoy.lift()
    for _ in range(4):
        decoy.update(); time.sleep(0.03)
    time.sleep(0.15); decoy.update()
    return decoy


# =========================================================================== live child
def run_live(args: argparse.Namespace) -> int:
    import tkinter as tk
    import numpy as np  # type: ignore
    import dxcam  # type: ignore
    from PIL import Image
    from tools import av_shell_action as A  # noqa: E402
    from tools import av_shell_capture as cap  # noqa: E402

    out_dir = Path(args.out); out_dir.mkdir(parents=True, exist_ok=True)
    root = tk.Tk(); root.title(TITLE); root.geometry(f"{WIN_W}x{WIN_H}+80+80"); root.resizable(False, False); root.configure(bg=st.BG)
    ws = {"save": 0, "clear": 0, "hits": 0}
    lbl = tk.Label(root, text=st.T1, bg=st.BG, fg=st.FG, font=("Segoe UI", 11)); lbl.place(x=20, y=20)
    status = tk.Label(root, text="", bg=st.BG, fg="#0a6b0a", font=("Segoe UI", 11)); status.place(x=130, y=70)
    def on_save():
        ws["hits"] += 1; ws["save"] += 1; lbl.configure(text=st.T2 if ws["save"] == 1 else st.T3); status.configure(text=st.STATUS)
    def on_clear():
        ws["hits"] += 1; ws["clear"] += 1; lbl.configure(text=st.T1); status.configure(text="")
    var = tk.BooleanVar(value=False)
    tk.Button(root, text=st.SAVE, bg="#e1e1e1", fg=st.FG, font=("Segoe UI", 11), relief="raised", bd=1,
              activebackground="#d0d0d0", command=on_save).place(x=20, y=56, width=64, height=30)
    tk.Button(root, text=st.CLEAR, bg="#e1e1e1", fg=st.FG, font=("Segoe UI", 11), relief="raised", bd=1,
              activebackground="#d0d0d0", command=on_clear).place(x=100, y=56, width=64, height=30)
    tk.Checkbutton(root, text=st.CHECK, variable=var, bg=st.BG, fg=st.FG, activebackground=st.BG,
                   selectcolor="#ffffff", font=("Segoe UI", 11)).place(x=20, y=100)
    root.update_idletasks(); root.deiconify()
    for _ in range(8):
        root.update_idletasks(); root.update(); time.sleep(0.03)
    time.sleep(0.2); root.update()
    x0, y0 = root.winfo_rootx(), root.winfo_rooty(); w, h = root.winfo_width(), root.winfo_height()
    hwnd = int(root.winfo_id()); pid = os.getpid()
    top = int(A.u32.GetParent(A.C.c_void_p(hwnd)) or hwnd)
    decoy = _make_decoy(x0, y0) if args.decoy == "auto" else None
    root.wm_attributes("-topmost", 1); root.update(); time.sleep(0.05)
    root.wm_attributes("-topmost", 0); root.update(); time.sleep(0.12); root.update()
    if decoy is not None:
        decoy.lift(); decoy.update(); time.sleep(0.1); decoy.update()
    target_rect = [x0, y0, w, h]
    report: dict[str, Any] = {"schema": SCHEMA, "requested_text": args.text, "expected": args.expect,
                              "title": TITLE, "hwnd": hwnd, "top_hwnd": top, "pid": pid,
                              "region": [x0, y0, x0 + w, y0 + h], "decoy": args.decoy,
                              "full_frames_saved": False, "frames": []}
    # ---- occlusion scan + capture policy (before any OCR read) ----
    sample = {"title": (x0 + 30, y0 + 30), "save": (x0 + 52, y0 + 72), "clear": (x0 + 132, y0 + 72)}
    scan = occlusion_scan(target_rect, top, pid, sample)
    plan = choose_capture(scan["visible_fraction"])
    report["occlusion"] = {"visible_fraction": scan["visible_fraction"], "intersects": scan["intersects"],
                           "occluders": scan["occluders"], "point_classes": scan["point_classes"],
                           "enum_count": scan["enum_count"], "z_index": scan["z_index"],
                           "windows_above_target": scan["windows_above_target"],
                           "shell_denied": scan["shell_denied"],
                           "hit_test_transparent_above": scan["hit_test_transparent_above"],
                           "plan": plan}
    use_clip = plan["clip_for_state"]
    cam = dxcam.create(output_idx=0, processor_backend="numpy")

    def grab_dxgi():
        for _ in range(12):
            root.update_idletasks(); root.update()
            f = cam.grab(region=(x0, y0, x0 + w, y0 + h), new_frame_only=True)
            if f is not None:
                return np.ascontiguousarray(np.asarray(f)[:, :, :3].astype("uint8", copy=False)).tobytes()
            time.sleep(0.1)
        return None

    def grab_state() -> tuple[str | None, bytes | None, float | None]:
        """One state-read frame per policy: DXGI crop or PrintWindow clip."""
        if not use_clip:
            rgb = grab_dxgi()
            return ("dxgi", rgb, None) if rgb is not None else (None, None, None)
        try:
            # hwnd = winfo_id = the TkChild CLIENT window (probe_child.py): PrintWindow on the
            # GetParent frame includes the title bar and shifts client content ~31px down.
            rgb, ms = oc.printwindow_client_rgb(hwnd, w, h)
            return "printwindow_clip", rgb, round(ms, 2)
        except Exception as exc:
            report.setdefault("fallbacks", []).append(f"printwindow failed: {exc}")
            rgb = grab_dxgi()
            return ("dxgi_fallback", rgb, None) if rgb is not None else (None, None, None)

    tess = args.tesseract or str(DEFAULT_TESS); env_tess = dict(os.environ, TESSDATA_PREFIX=str(Path(tess).parent / "tessdata"))
    wimg = Image.new("RGB", (64, 24), (245, 245, 245)); wp = str(out_dir / "roi_warmup.png"); wimg.save(wp)
    v1._tess_txt(tess, wp, env_tess)

    def _finish(v: dict[str, Any], click_sent: bool = False) -> int:
        report["verdict"] = v
        report["tk_state"] = dict(ws); report["widget_after"] = {"label": lbl.cget("text"), "status": status.cget("text")}
        (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        print(json.dumps({"verdict": v, "ocr_hit": report.get("ocr_hit"), "tk_state": dict(ws)}, ensure_ascii=False))
        try:
            if decoy is not None:
                decoy.destroy()
            root.destroy()
        except Exception:
            pass
        return 0

    # initial state frame + OCR per policy
    kind, f0, pw_ms = grab_state()
    if f0 is None:
        return _finish({"verdict": "UNKNOWN", "reason": "no initial frame", "confirmed": False, "click_sent": False})
    report["initial_capture"] = {"kind": kind, "printwindow_ms": pw_ms}
    t_init = time.perf_counter_ns()
    title_text, title_ms = _ocr_band(f0, w, TITLE_BAND, "roi_initial_title", out_dir, tess, env_tess)
    words, btn_ms = _ocr_band(f0, w, BTN_BAND, "roi_initial_buttons", out_dir, tess, env_tess, tsv=True)
    report["initial"] = {"title_text": title_text, "title_ms": round(title_ms, 2), "buttons_ms": round(btn_ms, 2),
                         "words": words, "scan_ms": round((time.perf_counter_ns() - t_init) / 1e6, 2),
                         "capture": kind}
    hit = v1.token_bbox(words, args.text, origin=(BTN_BAND[0], BTN_BAND[1]))
    report["ocr_hit"] = hit
    obs0 = A.win_observation(top, title=TITLE, max_age_ms=8000)
    expected_win = {"hwnd": obs0["hwnd"], "pid": obs0["pid"], "x": obs0["x"], "y": obs0["y"], "w": obs0["w"], "h": obs0["h"], "title": TITLE}
    ok, reasons = st.check_preconditions(A.win_observation(top, title=TITLE, max_age_ms=8000), expected_win)
    within = v1.anchor_in_window(hit["rect"], w, h) if hit else False
    reason = v1.refuse_reason(args.text, hit is not None, within, ok)
    report["guard"] = {"ok": ok, "reasons": reasons, "anchor_in_window": within}
    if reason is not None:
        v = v1.verdict_after(title_text, "", args.expect, refused=True, click_sent=False)
        v["reason"] = "refused: " + reason
        return _finish(v)
    ax, ay = hit["anchor"]; sx, sy = x0 + ax, y0 + ay
    report["click_target"] = {"window_xy": [ax, ay], "screen_xy": [sx, sy], "rect_window": hit["rect"]}
    # ---- anchor safety: the window under the anchor point must belong to the target ----
    ah = _window_from_point(sx, sy); aown = anchor_owner_class(ah, top)
    report["anchor_check"] = {"hwnd": ah, "owner": aown}
    if aown != "target":
        return _finish({"verdict": "UNKNOWN", "reason": f"refused: anchor-occluded (window at click point is {aown}, hwnd={ah})",
                        "confirmed": False, "click_sent": False})
    # guarded click: activation click on own title text, then real click at the OCR bbox centroid
    act = A.dispatch_click(x0 + 60, y0 + 30); root.update(); time.sleep(0.12); root.update()
    wnow = st.check_preconditions(A.win_observation(top, title=TITLE, max_age_ms=8000), expected_win)
    if not wnow[0]:
        v = v1.verdict_after(title_text, "", args.expect, refused=True, click_sent=False)
        return _finish(v)
    ah2 = _window_from_point(sx, sy)
    if anchor_owner_class(ah2, top) != "target":
        return _finish({"verdict": "UNKNOWN", "reason": "refused: anchor-occluded after activation (window changed)",
                        "confirmed": False, "click_sent": False})
    t_act = time.perf_counter() * 1000.0
    disp = A.dispatch_click(sx, sy)
    report["action"] = {"type": "system_click_at_ocr_bbox_centroid", "activation_ms": act["ms"],
                        "dispatch_ms": disp["ms"], "cursor": disp["cursor"],
                        "sent_down": disp["sent_down"], "sent_up": disp["sent_up"], "swapped": disp["swapped_buttons"]}
    # observe fresh frames: DXGI for diff; state reads per policy
    prev = f0; first_change = None; after_rois = []; per_frame = []
    for i in range(1, args.frames + 1):
        root.update_idletasks(); root.update(); time.sleep(args.interval); root.update()
        fr = grab_dxgi(); ts = time.perf_counter() * 1000.0
        if fr is None:
            per_frame.append({"frame": i, "changed": False}); continue
        changed = cap.tile_diff(prev, fr, w, h, args.tile)
        cd = cap.coalesce_tiles(changed, w, h, gap=1) if changed else []
        rois = []
        if changed:
            if first_change is None:
                first_change = round(ts - t_act, 2)
            rects = st.rois_for_tiles(cd, args.tile, w, h, args.margin)
            k2, s_rgb, _pm = grab_state() if use_clip else ("dxgi", fr, None)
            for k, rect in enumerate(rects):
                png = _crop_rgb_png(s_rgb if s_rgb is not None else fr, w, rect, str(out_dir / f"roi_after_{i}_{k}.png"))
                txt, ms = v1._tess_txt(tess, png, env_tess)
                rois.append({"rect": rect, "ocr_text": txt, "ms": round(ms, 2), "capture": k2})
            after_rois.append({"frame": i, "rois": rois})
        prev = fr; per_frame.append({"frame": i, "changed": bool(changed), "changed_tiles": cd, "rois": rois})
    after_text = " ".join(r["ocr_text"] for fr in after_rois for r in fr["rois"])
    report["frames"] = per_frame; report["after_rois"] = after_rois; report["after_text"] = after_text
    report["t_first_changed_frame_ms"] = first_change
    v = v1.verdict_after(title_text, after_text, args.expect, refused=False, click_sent=True, unchanged=first_change is None)
    report["verdict"] = v
    report["timings_ms"] = {"initial_scan": report["initial"]["scan_ms"], "initial_title_ocr": round(title_ms, 2),
                            "initial_buttons_tsv_ocr": round(btn_ms, 2), "action_dispatch": disp["ms"],
                            "t_first_changed_frame": first_change,
                            "after_ocr_ms": [r["ms"] for fr in after_rois for r in fr["rois"]]}
    return _finish(v)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-657 OCCLUSION-WIRE: occlusion-aware click-by-OCR-text")
    ap.add_argument("--out", required=True)
    ap.add_argument("--text", default="Save")
    ap.add_argument("--expect", default=None)
    ap.add_argument("--frames", type=int, default=4)
    ap.add_argument("--interval", type=float, default=0.15)
    ap.add_argument("--tile", type=int, default=16)
    ap.add_argument("--margin", type=int, default=10)
    ap.add_argument("--decoy", choices=["auto", "none"], default="none")
    ap.add_argument("--tesseract", default=None)
    ap.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.expect is None:
        a.expect = st.T2 if v1.normalise_token(a.text) == "save" else (st.T1 if v1.normalise_token(a.text) == "clear" else st.T2)
    if a.child:
        return run_live(a)
    proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--child",
                           "--out", a.out, "--text", a.text, "--expect", a.expect, "--frames", str(a.frames),
                           "--interval", str(a.interval), "--tile", str(a.tile), "--margin", str(a.margin),
                           "--decoy", a.decoy] + (["--tesseract", a.tesseract] if a.tesseract else []),
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=max(240, a.frames * 4 + 180))
    sys.stdout.write(proc.stdout or "")
    if proc.stderr:
        sys.stderr.write(proc.stderr[-1500:])
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
