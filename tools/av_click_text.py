#!/usr/bin/env python
"""T-654 CLICK-BY-OCR-TEXT — V1-loop extended: the agent asks "click text Save" (or Clear / an absent
name like Delete) and the CLICK TARGET is chosen from OCR of the own Tk window's button row, not from
pre-known widget geometry.

Own Tk window (av_shell_v1 layout, 560x220): title Label "Invoice export", real tk.Button Save
(first use → title "Export saved. Invoice 2026." + status "Saved"; later uses → "...2027."), real
tk.Button Clear (resets title to "Invoice export", empties status), Checkbutton "Auto-export".

Flow (live):
  1. capture own-window rect via DXGI dxcam (memory only) → initial OCR of the title band and the buttons
     band (the buttons row [0,46,560,44] crop is OCR'd with baseline Tesseract `-l eng --oem 3 --psm 6`,
     which T-652 measured reads "Save"/"Clear" exactly on their crops).
  2. token → bbox mapping: Tesseract TSV (`tsv` output) gives word boxes; words equal (case-insensitive)
     to the requested text are candidates; the candidate box is mapped from crop coordinates to window
     coordinates (add the band origin); the anchor is its centre.  The band row is read whole ("Save
     Clear" → words Save at bbox A, Clear at bbox B).
  3. guard: window alive/visible/own pid/hwnd/rect/title + anchor inside the window; requested text must
     be found by OCR — otherwise REFUSE: no click, verdict UNKNOWN (reason: text not found).
  4. real SendInput click at that centroid (activation click on the own title text first, SM_SWAPBUTTON
     handled); then fresh DXGI frames → tile diff → changed ROI OCR → CONFIRMED only if the expected new
     title text appears; UNKNOWN/refuted if nothing changed; MISMATCH otherwise.
  5. repeat for Clear: click text Clear via OCR; title returns to "Invoice export".

Pure stdlib helpers (tested): find_token, token_bbox, map_bbox, anchor_in_window, pick_action, verdict,
precondition guard (re-uses av_shell_task.check_preconditions).

CLI:
  python -B tools/av_click_text.py --text Save --out <dir> [--expect "Export saved. Invoice 2026."] [--frames 4]
  python -B tools/av_click_text.py --text Delete --out <dir>              # refusal demo (no click)
  python -B tools/av_click_text.py --session <dir> [--runs 3]            # 3 live runs: Save ×2 + refusal Delete (or Clear)
  (live runs need the T-624 dxcam venv python)
"""
from __future__ import annotations

import argparse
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

from tools import av_shell_task as st  # noqa: E402
from tools import av_ocr_topo as topo  # noqa: E402

SCHEMA = "agentview.click-text.v1"
TITLE = "AV shell task"
T1, T2, T3 = st.T1, st.T2, st.T3
WIN_W, WIN_H = 560, 220
BTN_BAND = [0, 46, 560, 44]      # buttons row crop (Save at x 20..84, Clear at x 100..164, y 56..86)
TITLE_BAND = [0, 0, 560, 55]
DEFAULT_TESS = st.DEFAULT_TESS


# =========================================================================== pure stdlib helpers
def normalise_token(s: str) -> str:
    return " ".join(str(s or "").split()).strip().lower()


def find_token(words: list[dict[str, Any]], token: str) -> list[dict[str, Any]]:
    """Words (Tesseract TSV rows mapped to {text,left,top,width,height,conf}) equal to ``token``
    (case-insensitive, whitespace-normalised).  Multi-word tokens match a run of consecutive words on
    the same line.  Returns candidate boxes in the same coordinate space as the input words."""
    parts = normalise_token(token).split()
    if not parts:
        return []
    got: list[dict[str, Any]] = []
    for i, w in enumerate(words):
        if normalise_token(w.get("text", "")) != parts[0]:
            continue
        run = [w]
        for k in range(1, len(parts)):
            j = i + k
            if j >= len(words) or normalise_token(words[j].get("text", "")) != parts[k]:
                run = None; break
            if abs(int(words[j].get("top", 0)) - int(w.get("top", 0))) > max(6, int(w.get("height", 10)) // 2):
                run = None; break
            run.append(words[j])
        if run:
            x0 = min(int(r.get("left", 0)) for r in run); y0 = min(int(r.get("top", 0)) for r in run)
            x1 = max(int(r.get("left", 0)) + int(r.get("width", 0)) for r in run); y1 = max(int(r.get("top", 0)) + int(r.get("height", 0)) for r in run)
            got.append({"text": " ".join(r.get("text", "") for r in run), "left": x0, "top": y0, "width": x1 - x0, "height": y1 - y0,
                        "conf": min(float(r.get("conf", 0)) for r in run), "words": len(run)})
    return got


def map_bbox(box: dict[str, Any], origin: tuple[int, int]) -> list[int]:
    """Map a word bbox from crop coords to window/screen coords (add the band origin)."""
    ox, oy = origin
    return [int(box.get("left", 0)) + ox, int(box.get("top", 0)) + oy, int(box.get("width", 0)), int(box.get("height", 0))]


def anchor_in_window(rect: list[int], win_w: int, win_h: int) -> bool:
    return 0 <= rect[0] < win_w and 0 <= rect[1] < win_h and rect[2] > 0 and rect[3] > 0 and rect[0] + rect[2] <= win_w and rect[1] + rect[3] <= win_h


def token_bbox(words: list[dict[str, Any]], token: str, origin: tuple[int, int] = (0, 0)) -> dict[str, Any] | None:
    """First OCR word box equal to token, mapped to window coords; {'rect','anchor'} or None."""
    cands = find_token(words, token)
    if not cands:
        return None
    rect = map_bbox(cands[0], origin)
    return {"rect": rect, "anchor": [rect[0] + rect[2] // 2, rect[1] + rect[3] // 2], "conf": cands[0].get("conf", 0.0), "found": len(cands)}


def refuse_reason(requested_text: str, found: bool, within_window: bool = True, guard_ok: bool = True) -> str | None:
    """Return refusal reason or None when the action may proceed."""
    if not guard_ok:
        return "precondition failed"
    if not found:
        return f"text '{requested_text}' not found by OCR"
    if not within_window:
        return "OCR bbox outside own window"
    return None


def verdict_after(before_text: str, after_text: str, expected: str, *, refused: bool = False, click_sent: bool = False, unchanged: bool | None = None) -> dict[str, Any]:
    """CONFIRMED only when the after OCR contains the expected new text (and a click was sent);
    refused → UNKNOWN; unchanged → UNKNOWN/refuted; other → MISMATCH."""
    if refused or not click_sent:
        return {"verdict": "UNKNOWN", "reason": "refused: no click dispatched", "confirmed": False}
    if topo.norm(expected) in topo.norm(after_text):
        return {"verdict": "CONFIRMED", "reason": "after observation contains expected text", "confirmed": True}
    if unchanged is True or topo.norm(before_text) == topo.norm(after_text):
        return {"verdict": "UNKNOWN", "reason": "refuted: no observed change (after == before)", "confirmed": False}
    return {"verdict": "MISMATCH", "reason": "changed but expected text not observed", "confirmed": False}


def pick_action(requested: str, word_boxes: dict[str, dict[str, Any] | None]) -> dict[str, Any]:
    """Given the OCR word index for a request, decide addressed element: {'refuse': bool, 'reason', 'anchor', 'rect'}."""
    b = word_boxes.get(normalise_token(requested)) if isinstance(word_boxes, dict) else None
    # also try direct key
    if b is None and isinstance(word_boxes, dict):
        b = word_boxes.get(requested)
    if b is None:
        return {"refuse": True, "reason": f"text '{requested}' not found by OCR", "anchor": None, "rect": None}
    return {"refuse": False, "reason": None, "anchor": list(b["anchor"]), "rect": list(b["rect"])}


def parse_tsv_words(tsv: str) -> list[dict[str, Any]]:
    """Tesseract TSV -> word boxes [{text,left,top,width,height,conf}] (level 5 rows only)."""
    words = []
    for raw in (tsv or "").splitlines():
        p = raw.split("\t")
        if len(p) < 12 or p[0].strip() != "5":
            continue
        try:
            left, top, width, height = int(p[6]), int(p[7]), int(p[8]), int(p[9])
            conf = float(p[10])
        except ValueError:
            continue
        t = p[11].strip()
        if t:
            words.append({"text": t, "left": left, "top": top, "width": width, "height": height, "conf": conf})
    return words


# =========================================================================== live child
def _tess_tsv(tess: str, png: str, env: dict[str, str], psm: str = "6") -> str:
    proc = subprocess.run([tess, png, "stdout", "-l", "eng", "--oem", "3", "--psm", psm, "-c", "tessedit_create_tsv=1"], capture_output=True, timeout=60, env=env, stdin=subprocess.DEVNULL)
    return proc.stdout.decode("utf-8", "replace")


def _tess_txt(tess: str, png: str, env: dict[str, str], psm: str = "6") -> tuple[str, float]:
    t0 = time.perf_counter_ns()
    proc = subprocess.run([tess, png, "stdout", "-l", "eng", "--oem", "3", "--psm", psm], capture_output=True, timeout=60, env=env, stdin=subprocess.DEVNULL)
    return proc.stdout.decode("utf-8", "replace").strip(), (time.perf_counter_ns() - t0) / 1e6


def run_live(args: argparse.Namespace) -> int:
    import tkinter as tk
    import numpy as np  # type: ignore
    import dxcam  # type: ignore
    from PIL import Image
    from tools import av_shell_capture as cap  # noqa: E402
    from tools import av_shell_action as A  # noqa: E402

    out_dir = Path(args.out); out_dir.mkdir(parents=True, exist_ok=True)
    root = tk.Tk(); root.title(TITLE); root.geometry(f"{WIN_W}x{WIN_H}+80+80"); root.resizable(False, False); root.configure(bg=st.BG)
    ws = {"save": 0, "clear": 0, "hits": 0}
    lbl = tk.Label(root, text=T1, bg=st.BG, fg=st.FG, font=("Segoe UI", 11)); lbl.place(x=20, y=20)
    status = tk.Label(root, text="", bg=st.BG, fg="#0a6b0a", font=("Segoe UI", 11)); status.place(x=130, y=70)
    def on_save():
        ws["hits"] += 1; ws["save"] += 1; lbl.configure(text=T2 if ws["save"] == 1 else T3); status.configure(text=st.STATUS)
    def on_clear():
        ws["hits"] += 1; ws["clear"] += 1; lbl.configure(text=T1); status.configure(text="")
    var = tk.BooleanVar(value=False)
    tk.Button(root, text=st.SAVE, bg="#e1e1e1", fg=st.FG, font=("Segoe UI", 11), relief="raised", bd=1, activebackground="#d0d0d0", command=on_save).place(x=20, y=56, width=64, height=30)
    tk.Button(root, text=st.CLEAR, bg="#e1e1e1", fg=st.FG, font=("Segoe UI", 11), relief="raised", bd=1, activebackground="#d0d0d0", command=on_clear).place(x=100, y=56, width=64, height=30)
    tk.Checkbutton(root, text=st.CHECK, variable=var, bg=st.BG, fg=st.FG, activebackground=st.BG, selectcolor="#ffffff", font=("Segoe UI", 11)).place(x=20, y=100)
    root.update_idletasks(); root.deiconify()
    for _ in range(8):
        root.update_idletasks(); root.update(); time.sleep(0.03)
    time.sleep(0.2); root.update()
    hwnd = int(root.winfo_id()); pid = os.getpid(); top = int(A.u32.GetParent(A.C.c_void_p(hwnd)) or hwnd)
    x0, y0 = root.winfo_rootx(), root.winfo_rooty(); w, h = root.winfo_width(), root.winfo_height()
    cam = dxcam.create(output_idx=0, processor_backend="numpy")
    def grab():
        f = cam.grab(region=(x0, y0, x0 + w, y0 + h), new_frame_only=True)
        return None if f is None else np.ascontiguousarray(np.asarray(f)[:, :, :3].astype("uint8", copy=False)).tobytes()
    def present():
        root.wm_attributes("-topmost", 1); root.update(); time.sleep(0.05); root.wm_attributes("-topmost", 0); root.update(); time.sleep(0.12); root.update()
    tess = args.tesseract or str(DEFAULT_TESS); env_tess = dict(os.environ, TESSDATA_PREFIX=str(Path(tess).parent / "tessdata"))
    report: dict[str, Any] = {"schema": SCHEMA, "requested_text": args.text, "expected": args.expect, "title": TITLE, "hwnd": hwnd, "top_hwnd": top, "pid": pid, "region": [x0, y0, x0 + w, y0 + h], "full_frames_saved": False, "frames": []}
    def crop_png(rgb: bytes, rect: list[int], tag: str) -> str:
        rx, ry, rw, rh = rect; stride = w * 3
        crop = b"".join(rgb[(ry + dy) * stride + rx * 3:(ry + dy) * stride + (rx + rw) * 3] for dy in range(rh))
        png = str(out_dir / f"{tag}.png"); Image.frombytes("RGB", (rw, rh), crop).save(png); return png
    # warm-up
    wimg = Image.new("RGB", (64, 24), (245, 245, 245)); wp = str(out_dir / "roi_warmup.png"); wimg.save(wp); _tess_txt(tess, wp, env_tess)
    present()
    f0 = None
    for _ in range(12):
        root.update_idletasks(); root.update(); f0 = grab()
        if f0 is not None: break
        time.sleep(0.1)
    if f0 is None:
        report["verdict"] = {"verdict": "UNKNOWN", "reason": "no initial frame from DXGI", "confirmed": False, "click_sent": False}
        (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"); print(json.dumps(report["verdict"])); return 0
    t_init = time.perf_counter_ns()
    # initial OCR: title band text + buttons band TSV words (psm 6)
    title_png = crop_png(f0, TITLE_BAND, "roi_initial_title"); title_text, title_ms = _tess_txt(tess, title_png, env_tess)
    btn_png = crop_png(f0, BTN_BAND, "roi_initial_buttons"); btn_tsv = _tess_tsv(tess, btn_png, env_tess); words = parse_tsv_words(btn_tsv)
    btn_ms = (time.perf_counter_ns() - t_init) / 1e6 - title_ms
    report["initial"] = {"title_text": title_text, "title_ms": round(title_ms, 2), "buttons_ms": round(btn_ms, 2), "words": words, "scan_ms": round((time.perf_counter_ns() - t_init) / 1e6, 2)}
    # token → bbox
    hit = token_bbox(words, args.text, origin=(BTN_BAND[0], BTN_BAND[1]))
    report["ocr_hit"] = hit
    obs0 = A.win_observation(top, title=TITLE, max_age_ms=8000)
    expected_win = {"hwnd": obs0["hwnd"], "pid": obs0["pid"], "x": obs0["x"], "y": obs0["y"], "w": obs0["w"], "h": obs0["h"], "title": TITLE}
    ok, reasons = st.check_preconditions(A.win_observation(top, title=TITLE, max_age_ms=8000), expected_win)
    within = anchor_in_window(hit["rect"], w, h) if hit else False
    reason = refuse_reason(args.text, hit is not None, within, ok)
    report["guard"] = {"ok": ok, "reasons": reasons, "anchor_in_window": within}
    if reason is not None:
        report["verdict"] = verdict_after(title_text, "", args.expect, refused=True, click_sent=False)
        report["verdict"]["reason"] = "refused: " + reason
        (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"); print(json.dumps({"verdict": report["verdict"], "ocr_hit": hit, "words": [x["text"] for x in words]})); 
        try: root.destroy()
        except Exception: pass
        return 0
    ax, ay = hit["anchor"]; sx, sy = x0 + ax, y0 + ay
    report["click_target"] = {"window_xy": [ax, ay], "screen_xy": [sx, sy], "rect_window": hit["rect"]}
    # guarded click: activation click on own title text, then real click at the OCR bbox centroid
    act = A.dispatch_click(x0 + 60, y0 + 30); root.update(); time.sleep(0.12); root.update()
    wnow = st.check_preconditions(A.win_observation(top, title=TITLE, max_age_ms=8000), expected_win)
    if not wnow[0]:
        report["verdict"] = verdict_after(title_text, "", args.expect, refused=True, click_sent=False)
        (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"); print(json.dumps(report["verdict"])); return 0
    t_act = time.perf_counter() * 1000.0
    disp = A.dispatch_click(sx, sy)
    report["action"] = {"type": "system_click_at_ocr_bbox_centroid", "activation_ms": act["ms"], "dispatch_ms": disp["ms"], "cursor": disp["cursor"], "sent_down": disp["sent_down"], "sent_up": disp["sent_up"], "swapped": disp["swapped_buttons"]}
    # observe fresh frames
    prev = f0; first_change = None; after_rois = []; per_frame = []
    for i in range(1, args.frames + 1):
        root.update_idletasks(); root.update(); time.sleep(args.interval); root.update()
        fr = grab(); ts = time.perf_counter() * 1000.0
        if fr is None:
            per_frame.append({"frame": i, "changed": False}); continue
        changed = cap.tile_diff(prev, fr, w, h, args.tile)
        cd = cap.coalesce_tiles(changed, w, h, gap=1) if changed else []
        rois = []
        if changed:
            if first_change is None: first_change = round(ts - t_act, 2)
            rects = st.rois_for_tiles(cd, args.tile, w, h, args.margin)
            for k, rect in enumerate(rects):
                png = crop_png(fr, rect, f"roi_after_{i}_{k}"); txt, ms = _tess_txt(tess, png, env_tess)
                rois.append({"rect": rect, "ocr_text": txt, "ms": round(ms, 2)})
            after_rois.append({"frame": i, "rois": rois})
        prev = fr; per_frame.append({"frame": i, "changed": bool(changed), "changed_tiles": cd, "rois": rois})
    after_text = " ".join(r["ocr_text"] for fr in after_rois for r in fr["rois"])
    report["frames"] = per_frame; report["after_rois"] = after_rois; report["after_text"] = after_text
    report["t_first_changed_frame_ms"] = first_change
    v = verdict_after(title_text, after_text, args.expect, refused=False, click_sent=True, unchanged=first_change is None)
    report["verdict"] = v
    report["tk_state"] = dict(ws); report["widget_after"] = {"label": lbl.cget("text"), "status": status.cget("text")}
    report["timings_ms"] = {"initial_scan": report["initial"]["scan_ms"], "initial_title_ocr": round(title_ms, 2), "initial_buttons_tsv_ocr": round(btn_ms, 2),
                            "action_dispatch": disp["ms"], "t_first_changed_frame": first_change, "after_ocr_ms": [r["ms"] for fr in after_rois for r in fr["rois"]]}
    (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps({"verdict": v, "ocr_hit": hit, "dispatch_ms": disp["ms"], "t_first_changed_frame_ms": first_change, "after_text": after_text, "tk_state": dict(ws), "widget_after": report["widget_after"]}, ensure_ascii=False))
    try: root.destroy()
    except Exception: pass
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-654 CLICK-BY-OCR-TEXT: click the button whose OCR'd text matches the request")
    ap.add_argument("--out", required=True)
    ap.add_argument("--text", default="Save")
    ap.add_argument("--expect", default=None)
    ap.add_argument("--frames", type=int, default=4)
    ap.add_argument("--interval", type=float, default=0.15)
    ap.add_argument("--tile", type=int, default=16)
    ap.add_argument("--margin", type=int, default=10)
    ap.add_argument("--tesseract", default=None)
    ap.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.expect is None:
        a.expect = T2 if topo.norm(a.text) == "save" else (T1 if topo.norm(a.text) == "clear" else T2)
    if a.child:
        return run_live(a)
    proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--child", "--out", a.out, "--text", a.text, "--expect", a.expect, "--frames", str(a.frames), "--interval", str(a.interval), "--tile", str(a.tile), "--margin", str(a.margin)] + (["--tesseract", a.tesseract] if a.tesseract else []),
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=max(180, a.frames * 4 + 120))
    sys.stdout.write(proc.stdout or "")
    if proc.stderr: sys.stderr.write(proc.stderr[-1500:])
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
