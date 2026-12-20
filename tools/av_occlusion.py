#!/usr/bin/env python
"""T-656 OWNERSHIP-CLIP — what to do when another window overlaps OUR target Tk window.

Live experiment with TWO own Tk windows only (no foreign window is captured/saved):
  target 560x220 like av_shell_v1: Label "Invoice export", tk.Button "Save", tk.Button "Clear", Checkbutton "Auto-export"
  decoy   a second own Tk Toplevel with large text "DECOY BLOCK" moved to cover part of the target.
Three capture modes on the SAME moment:
  (a) DXGI dxcam `grab(region=target rect)`  — composited desktop of the target rect → contains the overlaying decoy pixels
  (b) PrintWindow(target_hwnd, PW_RENDERFULLCONTENT) — per-hwnd client pixels of the target → does it exclude the occluder?
  (c) ownership/trust: WindowFromPoint(sample points) + rectangle intersection (pure) → a policy decision:
      prefer per-hwnd clipped capture for state reads/verdicts (PrintWindow may return black for foreign apps — honest limit);
      DXGI for fast diff when there is no occlusion + an occlusion check.
Measures: ms per capture, OCR of the title crop for each mode: target title read? decoy text present?
Also: occlusion check functions (pure stdlib): rect_intersects, visible_fraction, target_rect_intersections,
window_from_point_classify, occlusion_policy.

CLI (dxcam venv python):
  python -B tools/av_occlusion.py --out <dir> [--frames 3] [--overlap auto|none]
NEVER saves a full desktop frame: only crops needed for evidence are written (title crop of target rect and
title crop of PrintWindow capture; both own-window content; decoy is our own).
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

SCHEMA = "agentview.occlusion-probe.v1"
TITLE_T = "AV target window"
TITLE_D = "AV decoy window"
DECOY_TEXT = "DECOY BLOCK"
TARGET_TEXT = "Invoice export"
WIN_W, WIN_H = 560, 220
DECOY_W, DECOY_H = 300, 140
BG, FG = "#f4f4f4", "#101010"
DEFAULT_TESS = Path(os.environ.get("TEMP", "")) / "dsh-t592-ocr" / "portable" / "tesseract.exe"


# =========================================================================== pure stdlib: occlusion / ownership
def rect_intersects(a: list[int], b: list[int]) -> bool:
    if not isinstance(a, (list, tuple)) or not isinstance(b, (list, tuple)) or len(a) != 4 or len(b) != 4:
        return False
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    if aw <= 0 or ah <= 0 or bw <= 0 or bh <= 0:
        return False
    return ax < bx + bw and bx < ax + aw and ay < by + bh and by < ay + ah


def intersection_area(a: list[int], b: list[int]) -> int:
    if not isinstance(a, (list, tuple)) or not isinstance(b, (list, tuple)) or len(a) != 4 or len(b) != 4:
        return 0
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    if aw <= 0 or ah <= 0 or bw <= 0 or bh <= 0:
        return 0
    ix = max(0, min(ax + aw, bx + bw) - max(ax, bx)); iy = max(0, min(ay + ah, by + bh) - max(ay, by))
    return ix * iy


def visible_fraction(target: list[int], occluders: list[list[int]], grid: int = 16) -> float:
    """Fraction of the target rect NOT covered by any occluder (sampled on a grid of cell centres)."""
    x, y, w, h = target
    if w <= 0 or h <= 0:
        return 0.0
    total = seen = 0
    cy = y + 0.5
    while cy < y + h:
        cx = x + 0.5
        while cx < x + w:
            total += 1
            if not any(o[0] <= cx < o[0] + o[2] and o[1] <= cy < o[1] + o[3] for o in occluders):
                seen += 1
            cx += grid
        cy += grid
    return round(seen / total, 4) if total else 0.0


def target_rect_intersections(target: list[int], others: list[list[int]]) -> bool:
    """Does any other window's rect intersect the target rect?"""
    return any(rect_intersects(target, o) for o in others)


def window_from_point_classify(hwnd_under_point: int, target_hwnd: int, target_pid: int, top_hwnds_of_target: set[int] | None = None) -> str:
    """Classify a WindowFromPoint result: 'target' (same hwnd / target's top-level), 'other' (a different
    window covers the point), 'none' (no window at the point)."""
    if not hwnd_under_point:
        return "none"
    if hwnd_under_point == target_hwnd or (top_hwnds_of_target and hwnd_under_point in top_hwnds_of_target):
        return "target"
    return "other"


def occlusion_policy(visible: float, dxgi_ok: bool = True, clip_ok: bool = True) -> dict[str, Any]:
    """Policy from measurement: if any occlusion (visible < 1.0) and per-hwnd clipped capture works → prefer
    PrintWindow for state reads/verdicts (it excludes the occluder); DXGI diff only when visible == 1.0
    (fast path) or as a coarser diff when clip isn't available (with occlusion check)."""
    if visible >= 1.0:
        return {"use": "dxgi_rect", "reason": "no occlusion detected in rect", "clip_for_state": False}
    if clip_ok:
        return {"use": "printwindow_clip", "reason": "occluded: per-hwnd clipped capture excludes the occluder for state reads/verdicts", "clip_for_state": True}
    return {"use": "dxgi_rect_with_occlusion_check", "reason": "occluded and no per-hwnd clip: DXGI rect content may contain the occluder", "clip_for_state": False}


# =========================================================================== Win32 capture helpers
u32 = C.WinDLL("user32", use_last_error=True) if sys.platform.startswith("win") else None
g32 = C.WinDLL("gdi32", use_last_error=True) if sys.platform.startswith("win") else None


class _BI(C.Structure):
    _fields_ = [("biSize", C.c_uint32), ("biWidth", C.c_int32), ("biHeight", C.c_int32), ("biPlanes", C.c_uint16), ("biBitCount", C.c_uint16), ("biCompression", C.c_uint32), ("biSizeImage", C.c_uint32), ("biXPelsPerMeter", C.c_int32), ("biYPelsPerMeter", C.c_int32), ("biClrUsed", C.c_uint32), ("biClrImportant", C.c_uint32)]


def printwindow_client_rgb(hwnd: int, w: int, h: int) -> tuple[bytes, float]:
    """PrintWindow(PW_RENDERFULLCONTENT) of ONE hwnd's client area (w x h) into packed RGB24 bytes."""
    if u32 is not None:
        u32.PrintWindow.argtypes = [C.c_void_p, C.c_void_p, C.c_uint]; u32.PrintWindow.restype = C.c_int
        u32.GetDC.argtypes = [C.c_void_p]; u32.GetDC.restype = C.c_void_p
        u32.ReleaseDC.argtypes = [C.c_void_p, C.c_void_p]; u32.ReleaseDC.restype = C.c_int
        g32.CreateCompatibleDC.argtypes = [C.c_void_p]; g32.CreateCompatibleDC.restype = C.c_void_p
        g32.DeleteDC.argtypes = [C.c_void_p]; g32.DeleteDC.restype = C.c_int
        g32.CreateDIBSection.argtypes = [C.c_void_p, C.c_void_p, C.c_uint, C.POINTER(C.c_void_p), C.c_void_p, C.c_uint]; g32.CreateDIBSection.restype = C.c_void_p
        g32.SelectObject.argtypes = [C.c_void_p, C.c_void_p]; g32.SelectObject.restype = C.c_void_p
        g32.DeleteObject.argtypes = [C.c_void_p]; g32.DeleteObject.restype = C.c_int
        g32.GdiFlush.restype = C.c_int
    t0 = time.perf_counter_ns()
    bmi = _BI(); bmi.biSize = C.sizeof(_BI); bmi.biWidth = w; bmi.biHeight = -h; bmi.biPlanes = 1; bmi.biBitCount = 32; bmi.biCompression = 0
    src = u32.GetDC(C.c_void_p(hwnd)); mem = bmp = None
    try:
        mem = g32.CreateCompatibleDC(C.c_void_p(src)); bits = C.c_void_p()
        bmp = g32.CreateDIBSection(C.c_void_p(src), C.byref(bmi), 0, C.byref(bits), None, 0)
        g32.SelectObject(C.c_void_p(mem), C.c_void_p(bmp))
        ok = bool(u32.PrintWindow(C.c_void_p(hwnd), C.c_void_p(mem), 2))
        g32.GdiFlush()
        if not ok:
            raise RuntimeError("PrintWindow returned 0")
        raw = C.string_at(bits, w * h * 4)
        out = bytearray(w * h * 3); i = 0
        for p in range(0, len(raw), 4):
            out[i] = raw[p + 2]; out[i + 1] = raw[p + 1]; out[i + 2] = raw[p]; i += 3
        return bytes(out), (time.perf_counter_ns() - t0) / 1e6
    finally:
        if bmp: g32.DeleteObject(C.c_void_p(bmp))
        if mem: g32.DeleteDC(C.c_void_p(mem))
        if src: u32.ReleaseDC(C.c_void_p(hwnd), C.c_void_p(src))


def _rgb_to_png(rgb: bytes, w: int, h: int, path: str) -> None:
    from PIL import Image  # type: ignore
    Image.frombytes("RGB", (w, h), rgb).save(path)


def _ocr(tess: str, png: str, env: dict[str, str], psm: str = "6") -> tuple[str, float]:
    t0 = time.perf_counter_ns()
    proc = subprocess.run([tess, png, "stdout", "-l", "eng", "--oem", "3", "--psm", psm], capture_output=True, timeout=60, env=env, stdin=subprocess.DEVNULL)
    return proc.stdout.decode("utf-8", "replace").strip(), (time.perf_counter_ns() - t0) / 1e6


# =========================================================================== live (two own Tk windows)
def run_live(args: argparse.Namespace) -> int:
    import tkinter as tk
    import numpy as np  # type: ignore
    import dxcam  # type: ignore
    from PIL import Image
    from tools import av_shell_task as stm  # noqa: E402

    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    t0x, t0y = 100, 100
    target = tk.Tk(); target.title(TITLE_T); target.geometry(f"{WIN_W}x{WIN_H}+{t0x}+{t0y}"); target.resizable(False, False); target.configure(bg=BG)
    lbl = tk.Label(target, text=TARGET_TEXT, bg=BG, fg=FG, font=("Segoe UI", 11)); lbl.place(x=20, y=20)
    tk.Button(target, text="Save", bg="#e1e1e1", fg=FG, font=("Segoe UI", 11), relief="raised", bd=1).place(x=20, y=56, width=64, height=30)
    tk.Button(target, text="Clear", bg="#e1e1e1", fg=FG, font=("Segoe UI", 11), relief="raised", bd=1).place(x=100, y=56, width=64, height=30)
    tk.Checkbutton(target, text="Auto-export", bg=BG, fg=FG, activebackground=BG, selectcolor="#ffffff", font=("Segoe UI", 11)).place(x=20, y=100)
    decoy = tk.Toplevel(target); decoy.title(TITLE_D); decoy.configure(bg="#1b1b1b")
    decoy_lbl = tk.Label(decoy, text=DECOY_TEXT, bg="#1b1b1b", fg="#ffd400", font=("Segoe UI", 16, "bold")); decoy_lbl.pack(fill="both", expand=True)
    decoy.geometry(f"{DECOY_W}x{DECOY_H}+{t0x + 230}+{t0y + 5}")
    target.update_idletasks(); decoy.update_idletasks(); target.deiconify(); decoy.deiconify()
    for _ in range(8):
        target.update_idletasks(); target.update(); time.sleep(0.03)
    # bring target to a composited/DWM state, then raise decoy above it
    target.wm_attributes("-topmost", 1); target.update(); time.sleep(0.08); target.wm_attributes("-topmost", 0); target.update(); time.sleep(0.1); target.update()
    decoy.geometry(f"{DECOY_W}x{DECOY_H}+{t0x + 230}+{t0y + 5}"); decoy.lift(); decoy.update(); time.sleep(0.15); target.update(); decoy.update()
    thwnd = int(target.winfo_id()); dhwnd = int(decoy.winfo_id())
    ttop = int(u32.GetParent(C.c_void_p(thwnd)) or thwnd); dtop = int(u32.GetParent(C.c_void_p(dhwnd)) or dhwnd)
    tx, ty = target.winfo_rootx(), target.winfo_rooty(); tw, th = target.winfo_width(), target.winfo_height()
    dx, dy = decoy.winfo_rootx(), decoy.winfo_rooty(); dw, dh = decoy.winfo_width(), decoy.winfo_height()
    trect = [tx, ty, tw, th]; drect = [dx, dy, dw, dh]
    # WindowFromPoint classification on sample points
    class PT(C.Structure): _fields_ = [("x", C.c_long), ("y", C.c_long)]
    u32.WindowFromPoint.argtypes = [PT]; u32.WindowFromPoint.restype = C.c_void_p
    def wfp(x: int, y: int) -> int:
        return int(u32.WindowFromPoint(PT(x, y)) or 0)
    def ancestor_of(h: int, root_hwnd: int) -> bool:
        cur = h
        for _ in range(8):
            if cur == root_hwnd: return True
            parent = int(u32.GetParent(C.c_void_p(cur)) or 0)
            if not parent: break
            cur = parent
        return False
    def classify_at(x: int, y: int) -> str:
        h = wfp(x, y)
        if h == 0: return "none"
        if ancestor_of(h, ttop) or h == thwnd: return "target"
        if ancestor_of(h, dtop) or h == dhwnd: return "decoy"
        return "other"
    pts = {"title": [tx + 30, ty + 30], "save": [tx + 52, ty + 72], "clear": [tx + 132, ty + 72], "decoy_body": [dx + 150, dy + 70], "decoy_corner": [dx + 10, dy + 10]}
    point_classes = {k: classify_at(*p) for k, p in pts.items()}
    report: dict[str, Any] = {"schema": SCHEMA, "title_target": TITLE_T, "title_decoy": TITLE_D, "target_hwnd": thwnd, "target_top": ttop, "decoy_hwnd": dhwnd, "decoy_top": dtop,
                              "target_rect": trect, "decoy_rect": drect, "point_classes": point_classes, "frames": [], "full_frames_saved": False}
    # pure policy inputs
    inter = rect_intersects(trect, drect); vis = visible_fraction(trect, [drect]); pol = occlusion_policy(vis)
    report["policy_inputs"] = {"intersects": inter, "visible_fraction": vis, "policy": pol, "intersection_area": intersection_area(trect, drect)}
    tess = args.tesseract or str(DEFAULT_TESS); env = dict(os.environ, TESSDATA_PREFIX=str(Path(tess).parent / "tessdata"))
    wp = str(out / "roi_warmup.png"); Image.new("RGB", (64, 24), (245, 245, 245)).save(wp); _ocr(tess, wp, env)
    cam = dxcam.create(output_idx=0, processor_backend="numpy")
    region = (tx, ty, tx + tw, ty + th)
    for i in range(args.frames):
        target.update_idletasks(); target.update(); decoy.update(); time.sleep(0.05); target.update()
        # (a) DXGI region = target rect
        t = time.perf_counter_ns(); f = cam.grab(region=region, new_frame_only=False)
        while f is None:
            time.sleep(0.05); f = cam.grab(region=region, new_frame_only=False)
        dx_ms = (time.perf_counter_ns() - t) / 1e6
        dx_rgb = np.ascontiguousarray(np.asarray(f)[:, :, :3].astype("uint8", copy=False)).tobytes()
        # (b) PrintWindow of the target hwnd only
        pw_rgb, pw_ms = printwindow_client_rgb(thwnd, tw, th)
        # OCR crops: title band [0,0,560,55]; decoy-full check on the whole frame text (dxgi) vs printwindow
        fr: dict[str, Any] = {"frame": i, "dxgi_ms": round(dx_ms, 2), "printwindow_ms": round(pw_ms, 2)}
        if i == 0:
            _rgb_to_png(dx_rgb, tw, th, str(out / "dxgi_target_rect_title_band.png"))
            _rgb_to_png(pw_rgb, tw, th, str(out / "printwindow_target_title_band.png"))
        title_crop_dx = b"".join(dx_rgb[dy2 * tw * 3: dy2 * tw * 3 + min(tw, 560) * 3] for dy2 in range(55))
        title_crop_pw = b"".join(pw_rgb[dy2 * tw * 3: dy2 * tw * 3 + min(tw, 560) * 3] for dy2 in range(55))
        pdx = str(out / f"f{i}_dxgi_title.png"); _rgb_to_png(title_crop_dx, 560, 55, pdx)
        ppw = str(out / f"f{i}_printwindow_title.png"); _rgb_to_png(title_crop_pw, 560, 55, ppw)
        txt_dx, ms_dx = _ocr(tess, pdx, env); txt_pw, ms_pw = _ocr(tess, ppw, env)
        # also full-frame OCR? use title band only for target; for decoy presence look at title band + center band [230..530, 5..145]
        mid_dx = str(out / f"f{i}_dxgi_mid.png"); _rgb_to_png(b"".join(dx_rgb[yy * tw * 3 + 230 * 3: yy * tw * 3 + 530 * 3] for yy in range(5, min(th, 145))), 300, min(th, 145) - 5, mid_dx)
        mid_pw = str(out / f"f{i}_printwindow_mid.png"); _rgb_to_png(b"".join(pw_rgb[yy * tw * 3 + 230 * 3: yy * tw * 3 + 530 * 3] for yy in range(5, min(th, 145))), 300, min(th, 145) - 5, mid_pw)
        mdx, mm_dx = _ocr(tess, mid_dx, env); mpw, mm_pw = _ocr(tess, mid_pw, env)
        fr.update({"dxgi_title_ocr": txt_dx, "dxgi_title_ms": round(ms_dx, 2), "printwindow_title_ocr": txt_pw, "printwindow_title_ms": round(ms_pw, 2),
                   "dxgi_mid_ocr": mdx, "dxgi_mid_ms": round(mm_dx, 2), "printwindow_mid_ocr": mpw, "printwindow_mid_ms": round(mm_pw, 2),
                   "dxgi_title_has_target": TARGET_TEXT.lower() in txt_dx.lower(), "dxgi_mid_has_decoy": "decoy" in mdx.lower(),
                   "pw_title_has_target": TARGET_TEXT.lower() in txt_pw.lower(), "pw_mid_has_decoy": "decoy" in mpw.lower(),
                   "dxgi_title_has_decoy": "decoy" in txt_dx.lower() or "block" in txt_dx.lower()})
        report["frames"].append(fr)
    # sanity: PrintWindow of target while decoy overlays = target-only? also measure DXGI region without overlap: move decoy away
    decoy.geometry(f"{DECOY_W}x{DECOY_H}+{t0x + 700}+{t0y + 350}"); decoy.update(); time.sleep(0.15); target.update()
    dx2, dy2 = decoy.winfo_rootx(), decoy.winfo_rooty()
    report["moved_decoy_rect"] = [dx2, dy2, decoy.winfo_width(), decoy.winfo_height()]
    report["policy_after_move"] = {"visible_fraction": visible_fraction(trect, [report["moved_decoy_rect"]]), "intersects": rect_intersects(trect, report["moved_decoy_rect"])}
    t = time.perf_counter_ns(); f = cam.grab(region=region, new_frame_only=False)
    while f is None:
        time.sleep(0.05); f = cam.grab(region=region, new_frame_only=False)
    dx_ms2 = (time.perf_counter_ns() - t) / 1e6
    dx_rgb2 = np.ascontiguousarray(np.asarray(f)[:, :, :3].astype("uint8", copy=False)).tobytes()
    pdx2 = str(out / "no_overlap_dxgi_title.png"); _rgb_to_png(b"".join(dx_rgb2[yy * tw * 3: yy * tw * 3 + 560 * 3] for yy in range(55)), 560, 55, pdx2)
    txt2, ms2 = _ocr(tess, pdx2, env)
    report["no_overlap"] = {"dxgi_ms": round(dx_ms2, 2), "dxgi_title_ocr": txt2, "title_ms": round(ms2, 2), "title_has_target": TARGET_TEXT.lower() in txt2.lower()}
    report["summary"] = {"target_title_read_by_dxgi_with_overlap": all(f["dxgi_title_has_target"] for f in report["frames"]),
                         "decoy_present_in_dxgi_mid": all(f["dxgi_mid_has_decoy"] for f in report["frames"]),
                         "printwindow_title_has_target": all(f["pw_title_has_target"] for f in report["frames"]),
                         "printwindow_decoy_absent": all(not f["pw_mid_has_decoy"] for f in report["frames"]),
                         "dxgi_ms_mean": round(sum(f["dxgi_ms"] for f in report["frames"]) / len(report["frames"]), 2),
                         "printwindow_ms_mean": round(sum(f["printwindow_ms"] for f in report["frames"]) / len(report["frames"]), 2)}
    (out / "occlusion-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps({"summary": report["summary"], "policy_inputs": report["policy_inputs"], "point_classes": point_classes}, ensure_ascii=False))
    try: decoy.destroy(); target.destroy()
    except Exception: pass
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-656 OWNERSHIP-CLIP: overlap of two own Tk windows; DXGI region vs PrintWindow per-hwnd")
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames", type=int, default=3)
    ap.add_argument("--tesseract", default=None)
    ap.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.child:
        return run_live(a)
    proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--child", "--out", a.out, "--frames", str(a.frames)] + (["--tesseract", a.tesseract] if a.tesseract else []),
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=max(180, a.frames * 4 + 120))
    sys.stdout.write(proc.stdout or "")
    if proc.stderr: sys.stderr.write(proc.stderr[-1500:])
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
