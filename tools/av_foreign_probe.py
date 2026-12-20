#!/usr/bin/env python
"""T-663 FOREIGN-WINDOW CAPTURE PROBE — measured capture-policy data on a genuinely
FOREIGN (non-Tk) Win32 window: the real notepad.exe.

Gap closed: docs/nexus/AV-SHELL-INVENTORY-R0.md section 3 gap 2 — every prior live
number came from our own Tk windows; PrintWindow on foreign windows was documented
as "may return black" but never measured.

Method:
  1. write a temp .txt containing a known ASCII probe string;
  2. subprocess.Popen(["notepad.exe", path]) — a foreign window we spawned;
  3. find its HWND via EnumWindows matching the child PID (never touch other windows);
  4. per frame capture via three paths:
       (a) PrintWindow PW_RENDERFULLCONTENT (flag=2), client-area DC
       (b) PrintWindow PW_CLIENTONLY        (flag=1), client-area DC
       (c) DXGI desktop-region grab of the full window rect (dxcam)
     record capture ms, image WxH, pixel stats (mean luma, stddev, %pure-black),
     OCR text + classification vs the known string, OCR ms;
  5. optional --occlude: raise a small OWN Tk window over half of notepad, repeat
     one frame per path (DXGI should show decoy pixels; PW should exclude them);
  6. negative controls: OCR a solid-black frame and a text-covered frame — both
     must NOT produce the probe string;
  7. taskkill the notepad PID afterwards.

Run with the T-624 dxcam venv python (needs dxcam/PIL/numpy/tkinter):
  %TEMP%\\av-dxcam-t624\\venv\\Scripts\\python.exe -B tools/av_foreign_probe.py --out <dir> [--frames 3] [--occlude]
"""
from __future__ import annotations

import argparse
import ctypes as C
import ctypes.wintypes as WT
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

SCHEMA = "agentview.foreign-capture-probe.v1"
PROBE_TEXT = "HERNESS FOREIGN CAPTURE PROBE 12345"
OCCLUDER_TEXT = "T663 OCCLUDER DECOY"
DEFAULT_TESS = Path(os.environ.get("TEMP", "")) / "dsh-t592-ocr" / "portable" / "tesseract.exe"
PW_CLIENTONLY = 1
PW_RENDERFULLCONTENT = 2

u32 = C.WinDLL("user32", use_last_error=True) if sys.platform.startswith("win") else None
g32 = C.WinDLL("gdi32", use_last_error=True) if sys.platform.startswith("win") else None


class _BI(C.Structure):
    _fields_ = [("biSize", C.c_uint32), ("biWidth", C.c_int32), ("biHeight", C.c_int32),
                ("biPlanes", C.c_uint16), ("biBitCount", C.c_uint16), ("biCompression", C.c_uint32),
                ("biSizeImage", C.c_uint32), ("biXPelsPerMeter", C.c_int32), ("biYPelsPerMeter", C.c_int32),
                ("biClrUsed", C.c_uint32), ("biClrImportant", C.c_uint32)]


def _setup_windll() -> None:
    if u32 is None:
        return
    u32.PrintWindow.argtypes = [C.c_void_p, C.c_void_p, C.c_uint]; u32.PrintWindow.restype = C.c_int
    u32.GetDC.argtypes = [C.c_void_p]; u32.GetDC.restype = C.c_void_p
    u32.ReleaseDC.argtypes = [C.c_void_p, C.c_void_p]; u32.ReleaseDC.restype = C.c_int
    u32.GetClientRect.argtypes = [C.c_void_p, C.POINTER(RECT_)]; u32.GetClientRect.restype = C.c_int
    u32.ClientToScreen.argtypes = [C.c_void_p, C.POINTER(WT.POINT)]; u32.ClientToScreen.restype = C.c_int
    u32.GetWindowRect.argtypes = [C.c_void_p, C.POINTER(RECT_)]; u32.GetWindowRect.restype = C.c_int
    u32.GetWindowTextW.argtypes = [C.c_void_p, C.c_wchar_p, C.c_int]; u32.GetWindowTextW.restype = C.c_int
    u32.GetClassNameW.argtypes = [C.c_void_p, C.c_wchar_p, C.c_int]; u32.GetClassNameW.restype = C.c_int
    u32.IsWindowVisible.argtypes = [C.c_void_p]; u32.IsWindowVisible.restype = C.c_int
    u32.IsIconic.argtypes = [C.c_void_p]; u32.IsIconic.restype = C.c_int
    u32.ShowWindow.argtypes = [C.c_void_p, C.c_int]; u32.ShowWindow.restype = C.c_int
    u32.EnumWindows.argtypes = [C.WINFUNCTYPE(C.c_int, C.c_void_p, C.c_void_p), C.c_void_p]; u32.EnumWindows.restype = C.c_int
    u32.GetWindowThreadProcessId.argtypes = [C.c_void_p, C.POINTER(C.c_uint32)]; u32.GetWindowThreadProcessId.restype = C.c_uint32
    u32.SetWindowPos.argtypes = [C.c_void_p, C.c_void_p, C.c_int, C.c_int, C.c_int, C.c_int, C.c_uint]; u32.SetWindowPos.restype = C.c_int
    u32.SetForegroundWindow.argtypes = [C.c_void_p]; u32.SetForegroundWindow.restype = C.c_int
    u32.GetAncestor.argtypes = [C.c_void_p, C.c_uint]; u32.GetAncestor.restype = C.c_void_p
    u32.WindowFromPoint.argtypes = [WT.POINT]; u32.WindowFromPoint.restype = C.c_void_p
    g32.CreateCompatibleDC.argtypes = [C.c_void_p]; g32.CreateCompatibleDC.restype = C.c_void_p
    g32.DeleteDC.argtypes = [C.c_void_p]; g32.DeleteDC.restype = C.c_int
    g32.CreateDIBSection.argtypes = [C.c_void_p, C.c_void_p, C.c_uint, C.POINTER(C.c_void_p), C.c_void_p, C.c_uint]; g32.CreateDIBSection.restype = C.c_void_p
    g32.SelectObject.argtypes = [C.c_void_p, C.c_void_p]; g32.SelectObject.restype = C.c_void_p
    g32.DeleteObject.argtypes = [C.c_void_p]; g32.DeleteObject.restype = C.c_int
    g32.GdiFlush.restype = C.c_int


class RECT_(C.Structure):
    _fields_ = [("left", C.c_long), ("top", C.c_long), ("right", C.c_long), ("bottom", C.c_long)]


def find_foreign_hwnd(title_needsle: str) -> tuple[int, str, str, int]:
    """Top-level visible window whose title contains `title_needsle` (our probe file name).
    The Store Notepad launcher re-parents the real window to a different PID, so we match
    by window title — still only ever OUR spawned window. Returns (hwnd, title, class, pid)."""
    found: list[tuple[int, str, str, int]] = []
    WNDENUM = C.WINFUNCTYPE(C.c_int, C.c_void_p, C.c_void_p)

    @WNDENUM
    def cb(hwnd, _lp):
        if not u32.IsWindowVisible(C.c_void_p(hwnd)):
            return 1
        buf = C.create_unicode_buffer(512); u32.GetWindowTextW(C.c_void_p(hwnd), buf, 512)
        if title_needsle.lower() in buf.value.lower():
            wp = C.c_uint32(0)
            u32.GetWindowThreadProcessId(C.c_void_p(hwnd), C.byref(wp))
            cls = C.create_unicode_buffer(256); u32.GetClassNameW(C.c_void_p(hwnd), cls, 256)
            found.append((int(hwnd), buf.value, cls.value, int(wp.value)))
        return 1

    u32.EnumWindows(cb, 0)
    return found[0] if found else (0, "", "", 0)


def window_rects(hwnd: int) -> dict[str, Any]:
    wr = RECT_(); u32.GetWindowRect(C.c_void_p(hwnd), C.byref(wr))
    cr = RECT_(); u32.GetClientRect(C.c_void_p(hwnd), C.byref(cr))
    pt = WT.POINT(cr.left, cr.top); u32.ClientToScreen(C.c_void_p(hwnd), C.byref(pt))
    cw = cr.right - cr.left; ch = cr.bottom - cr.top
    return {"window": [wr.left, wr.top, wr.right - wr.left, wr.bottom - wr.top],
            "client": [pt.x, pt.y, cw, ch]}


def printwindow_rgb(hwnd: int, w: int, h: int, flags: int) -> tuple[bytes, float, int]:
    """PrintWindow of ONE hwnd's client area (w x h) into packed RGB24; returns (rgb, ms, rc)."""
    t0 = time.perf_counter_ns()
    bmi = _BI(); bmi.biSize = C.sizeof(_BI); bmi.biWidth = w; bmi.biHeight = -h
    bmi.biPlanes = 1; bmi.biBitCount = 32; bmi.biCompression = 0
    src = u32.GetDC(C.c_void_p(hwnd)); mem = bmp = None
    try:
        mem = g32.CreateCompatibleDC(C.c_void_p(src)); bits = C.c_void_p()
        bmp = g32.CreateDIBSection(C.c_void_p(src), C.byref(bmi), 0, C.byref(bits), None, 0)
        g32.SelectObject(C.c_void_p(mem), C.c_void_p(bmp))
        rc = int(u32.PrintWindow(C.c_void_p(hwnd), C.c_void_p(mem), flags))
        g32.GdiFlush()
        raw = C.string_at(bits, w * h * 4) if bits else b""
        out = bytearray(w * h * 3); i = 0
        for p in range(0, len(raw), 4):
            out[i] = raw[p + 2]; out[i + 1] = raw[p + 1]; out[i + 2] = raw[p]; i += 3
        return bytes(out), (time.perf_counter_ns() - t0) / 1e6, rc
    finally:
        if bmp: g32.DeleteObject(C.c_void_p(bmp))
        if mem: g32.DeleteDC(C.c_void_p(mem))
        if src: u32.ReleaseDC(C.c_void_p(hwnd), C.c_void_p(src))


def pixel_stats(rgb: bytes, w: int, h: int) -> dict[str, Any]:
    """Pure-black %, near-black %, mean luma, luma stddev over RGB24 bytes."""
    n = w * h
    black = near = 0; s = 0.0; s2 = 0.0
    for p in range(0, len(rgb) - 2, 3):
        r, g, b = rgb[p], rgb[p + 1], rgb[p + 2]
        if r == 0 and g == 0 and b == 0:
            black += 1
        if r < 16 and g < 16 and b < 16:
            near += 1
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        s += lum; s2 += lum * lum
    mean = s / n if n else 0.0
    var = max(0.0, s2 / n - mean * mean) if n else 0.0
    return {"w": w, "h": h, "pixels": n, "pure_black_pct": round(100.0 * black / n, 3) if n else 0.0,
            "near_black_pct": round(100.0 * near / n, 3) if n else 0.0,
            "mean_luma": round(mean, 2), "luma_stddev": round(var ** 0.5, 2)}


def _norm(t: str) -> str:
    return " ".join(t.split()).upper()


def classify_ocr(raw: str) -> str:
    t = _norm(raw)
    if not t:
        return "empty"
    full = _norm(PROBE_TEXT)
    if full in t:
        return "exact"
    # partial: any distinctive token of the probe string present
    for tok in ("HERNESS", "FOREIGN", "CAPTURE", "PROBE", "12345"):
        if tok in t:
            return "partial"
    return "no-match"


def _ocr(tess: str, png: str, env: dict[str, str], psm: str = "6") -> tuple[str, float]:
    t0 = time.perf_counter_ns()
    proc = subprocess.run([tess, png, "stdout", "-l", "eng", "--oem", "3", "--psm", psm],
                          capture_output=True, timeout=90, env=env, stdin=subprocess.DEVNULL)
    return proc.stdout.decode("utf-8", "replace").strip(), (time.perf_counter_ns() - t0) / 1e6


def run_live(args: argparse.Namespace) -> int:
    import numpy as np  # type: ignore
    import dxcam  # type: ignore
    from PIL import Image

    _setup_windll()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    tmpdir = Path(tempfile.gettempdir())
    txt_path = tmpdir / "av_foreign_probe_input.txt"
    txt_path.write_text(PROBE_TEXT + "\n", encoding="ascii")

    report: dict[str, Any] = {"schema": SCHEMA, "probe_text": PROBE_TEXT, "occluder_text": OCCLUDER_TEXT,
                              "frames_requested": args.frames, "occlude": bool(args.occlude),
                              "runs": []}

    proc = subprocess.Popen(["notepad.exe", str(txt_path)])
    launcher_pid = proc.pid
    needle = txt_path.name  # window title contains "<file> - Notepad"
    hwnd = 0; title = ""; wclass = ""; win_pid = 0
    try:
        # wait for the window to appear, restore if minimized, settle
        deadline = time.time() + 20
        while time.time() < deadline:
            hwnd, title, wclass, win_pid = find_foreign_hwnd(needle)
            if hwnd:
                if u32.IsIconic(C.c_void_p(hwnd)):
                    u32.ShowWindow(C.c_void_p(hwnd), 9)  # SW_RESTORE
                break
            time.sleep(0.25)
        if not hwnd:
            report["error"] = f"notepad window (title ~{needle!r}) not found within 20s"
            (out / "foreign-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
            return 2
        time.sleep(1.0)  # settle: text layout + DWM composition
        # raise OUR spawned window so DXGI region capture sees it, not whatever is on top.
        # TOPMOST->NOTOPMOST nudge (same trick as the Tk fixtures) + SetForegroundWindow.
        HWND_TOPMOST = C.c_void_p(-1); HWND_NOTOPMOST = C.c_void_p(-2)
        SWP_NOMOVE, SWP_NOSIZE = 0x0002, 0x0001
        u32.SetWindowPos(C.c_void_p(hwnd), HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE)
        time.sleep(0.15)
        u32.SetWindowPos(C.c_void_p(hwnd), HWND_NOTOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE)
        fg_rc = int(u32.SetForegroundWindow(C.c_void_p(hwnd)))
        time.sleep(0.4)
        rects = window_rects(hwnd)
        wr = rects["window"]; cr = rects["client"]
        # what does the desktop actually show at the window centre? (DXGI sees this)
        centre = WT.POINT(wr[0] + wr[2] // 2, wr[1] + wr[3] // 2)
        hw_under = int(u32.WindowFromPoint(centre) or 0)
        root_under = int(u32.GetAncestor(C.c_void_p(hw_under), 2) or 0)  # GA_ROOT
        root_self = int(u32.GetAncestor(C.c_void_p(hwnd), 2) or hwnd)
        report["window"] = {"launcher_pid": launcher_pid, "window_pid": win_pid, "hwnd": hwnd,
                            "title": title, "class": wclass,
                            "window_rect": wr, "client_rect": cr,
                            "set_foreground_rc": fg_rc,
                            "wfp_centre_hwnd": hw_under, "wfp_centre_is_self": bool(hw_under == hwnd or root_under == root_self),
                            "iconic": bool(u32.IsIconic(C.c_void_p(hwnd)))}

        tess = args.tesseract or str(DEFAULT_TESS)
        env_tess = dict(os.environ, TESSDATA_PREFIX=str(Path(tess).parent / "tessdata"))
        # tesseract warm-up (blank frame) — doubles as nothing; real negative control later
        warm = out / "roi_warmup.png"; Image.new("RGB", (64, 24), (245, 245, 245)).save(warm)
        _ocr(tess, str(warm), env_tess)

        cam = dxcam.create(output_idx=0, processor_backend="numpy")
        dxgi_region = (wr[0], wr[1], wr[0] + wr[2], wr[1] + wr[3])
        cw, ch = cr[2], cr[3]

        def save_rgb(rgb: bytes, w: int, h: int, path: Path) -> None:
            Image.frombytes("RGB", (w, h), rgb).save(path)

        def grab_dxgi() -> tuple[bytes, int, int, float] | None:
            t = time.perf_counter_ns()
            f = cam.grab(region=dxgi_region, new_frame_only=False)
            tries = 0
            while f is None and tries < 20:
                time.sleep(0.05); tries += 1
                f = cam.grab(region=dxgi_region, new_frame_only=False)
            if f is None:
                return None
            ms = (time.perf_counter_ns() - t) / 1e6
            arr = np.ascontiguousarray(np.asarray(f)[:, :, :3].astype("uint8", copy=False))
            return arr.tobytes(), arr.shape[1], arr.shape[0], ms

        runs = []
        for i in range(args.frames):
            run: dict[str, Any] = {"frame": i, "paths": {}}
            # (a) PW_RENDERFULLCONTENT, client area
            rgb, ms, rc = printwindow_rgb(hwnd, cw, ch, PW_RENDERFULLCONTENT)
            png = out / f"f{i}_pw_fullcontent.png"; save_rgb(rgb, cw, ch, png)
            txt, oms = _ocr(tess, str(png), env_tess)
            run["paths"]["pw_renderfullcontent"] = {"rc": rc, "ms": round(ms, 2), **pixel_stats(rgb, cw, ch),
                                                    "ocr": txt, "ocr_ms": round(oms, 2),
                                                    "ocr_class": classify_ocr(txt), "png": png.name}
            # (b) PW_CLIENTONLY, client area
            rgb2, ms2, rc2 = printwindow_rgb(hwnd, cw, ch, PW_CLIENTONLY)
            png2 = out / f"f{i}_pw_clientonly.png"; save_rgb(rgb2, cw, ch, png2)
            txt2, oms2 = _ocr(tess, str(png2), env_tess)
            run["paths"]["pw_clientonly"] = {"rc": rc2, "ms": round(ms2, 2), **pixel_stats(rgb2, cw, ch),
                                              "ocr": txt2, "ocr_ms": round(oms2, 2),
                                              "ocr_class": classify_ocr(txt2), "png": png2.name}
            # (c) DXGI region of full window rect
            g = grab_dxgi()
            if g is None:
                run["paths"]["dxgi_region"] = {"error": "dxcam.grab returned None 20x"}
            else:
                rgb3, gw, gh, ms3 = g
                png3 = out / f"f{i}_dxgi_region.png"; save_rgb(rgb3, gw, gh, png3)
                txt3, oms3 = _ocr(tess, str(png3), env_tess)
                run["paths"]["dxgi_region"] = {"ms": round(ms3, 2), **pixel_stats(rgb3, gw, gh),
                                               "ocr": txt3, "ocr_ms": round(oms3, 2),
                                               "ocr_class": classify_ocr(txt3), "png": png3.name}
            runs.append(run)
            time.sleep(0.3)
        report["runs"] = runs

        # ---- optional occlusion sub-test: own Tk decoy over half of notepad ----
        if args.occlude:
            occ = {"attempted": True}
            try:
                import tkinter as tk
                decoy = tk.Tk(); decoy.title("T663 occluder (own Tk)")
                decoy.configure(bg="#102030")
                tk.Label(decoy, text=OCCLUDER_TEXT, bg="#102030", fg="#ffe600",
                         font=("Segoe UI", 14, "bold")).pack(fill="both", expand=True)
                ow = max(200, wr[2] // 2); oh = max(120, wr[3] // 2)
                ox = wr[0] + wr[2] // 4; oy = wr[1] + wr[3] // 2 - oh // 2
                decoy.geometry(f"{ow}x{oh}+{ox}+{oy}"); decoy.resizable(False, False)
                decoy.wm_attributes("-topmost", 1)
                decoy.update_idletasks(); decoy.deiconify()
                for _ in range(6):
                    decoy.update_idletasks(); decoy.update(); time.sleep(0.03)
                time.sleep(0.4); decoy.update()
                # verify z-order: what is actually on top at the decoy centre and notepad centre?
                def _wfp_self(px: int, py: int) -> dict[str, Any]:
                    hh = int(u32.WindowFromPoint(WT.POINT(px, py)) or 0)
                    rr = int(u32.GetAncestor(C.c_void_p(hh), 2) or 0)
                    rs = int(u32.GetAncestor(C.c_void_p(hwnd), 2) or hwnd)
                    rd = int(u32.GetAncestor(C.c_void_p(int(decoy.winfo_id())), 2) or int(decoy.winfo_id()))
                    who = "self" if (hh == hwnd or rr == rs) else ("decoy" if (hh == int(decoy.winfo_id()) or rr == rd) else "other")
                    return {"hwnd": hh, "who": who}
                occ["decoy_rect"] = [ox, oy, ow, oh]
                occ["zorder"] = {"at_decoy_centre": _wfp_self(ox + ow // 2, oy + oh // 2),
                                 "at_notepad_centre": _wfp_self(wr[0] + wr[2] // 2, wr[1] + wr[3] // 2)}
                oruns = []
                for i in range(args.occlude_frames):
                    r: dict[str, Any] = {"frame": i, "paths": {}}
                    rgb, ms, rc = printwindow_rgb(hwnd, cw, ch, PW_RENDERFULLCONTENT)
                    png = out / f"occ{i}_pw_fullcontent.png"; save_rgb(rgb, cw, ch, png)
                    txt, oms = _ocr(tess, str(png), env_tess)
                    r["paths"]["pw_renderfullcontent"] = {"rc": rc, "ms": round(ms, 2), **pixel_stats(rgb, cw, ch),
                                                          "ocr": txt, "ocr_ms": round(oms, 2),
                                                          "ocr_class": classify_ocr(txt), "png": png.name}
                    g = grab_dxgi()
                    if g is None:
                        r["paths"]["dxgi_region"] = {"error": "dxcam.grab returned None"}
                    else:
                        rgb3, gw, gh, ms3 = g
                        png3 = out / f"occ{i}_dxgi_region.png"; save_rgb(rgb3, gw, gh, png3)
                        txt3, oms3 = _ocr(tess, str(png3), env_tess)
                        r["paths"]["dxgi_region"] = {"ms": round(ms3, 2), **pixel_stats(rgb3, gw, gh),
                                                     "ocr": txt3, "ocr_ms": round(oms3, 2),
                                                     "ocr_class": classify_ocr(txt3), "png": png3.name,
                                                     "has_occluder_text": OCCLUDER_TEXT.split()[0] in _norm(txt3)}
                    oruns.append(r); time.sleep(0.3)
                occ["runs"] = oruns
                try: decoy.destroy()
                except Exception: pass
            except Exception as exc:  # noqa: BLE001
                occ["error"] = f"{type(exc).__name__}: {exc}"
            report["occlusion"] = occ

        # ---- negative controls ----
        neg = {}
        black_png = out / "neg_black.png"
        Image.new("RGB", (400, 120), (0, 0, 0)).save(black_png)
        txt, oms = _ocr(tess, str(black_png), env_tess)
        neg["black_frame"] = {"png": black_png.name, "ocr": txt, "ocr_ms": round(oms, 2),
                              "class": classify_ocr(txt), "must_not_match": classify_ocr(txt) != "exact" and classify_ocr(txt) != "partial"}
        # covered frame: take last DXGI (or PW) capture and paint a solid box over the text area
        src_png = out / f"f{args.frames - 1}_dxgi_region.png"
        if not src_png.exists():
            src_png = out / f"f{args.frames - 1}_pw_fullcontent.png"
        if src_png.exists():
            im = Image.open(src_png).convert("RGB")
            W, H = im.size
            # cover top-left quadrant where the notepad text lives
            from PIL import ImageDraw
            d = ImageDraw.Draw(im)
            d.rectangle([0, 0, W // 2, H // 2], fill=(30, 30, 30))
            cov_png = out / "neg_covered.png"; im.save(cov_png)
            txtc, omsc = _ocr(tess, str(cov_png), env_tess)
            neg["covered_frame"] = {"png": cov_png.name, "src": src_png.name, "ocr": txtc, "ocr_ms": round(omsc, 2),
                                    "class": classify_ocr(txtc), "must_not_match": classify_ocr(txtc) != "exact"}
        else:
            neg["covered_frame"] = {"error": "no source capture to cover"}
        report["negative_controls"] = neg

        # ---- summary ----
        def agg(path: str) -> dict[str, Any]:
            rows = [r["paths"].get(path) for r in runs]
            rows = [x for x in rows if x and "error" not in x]
            if not rows:
                return {"n": 0}
            return {"n": len(rows),
                    "rc_all_ok": all(x.get("rc", 1) != 0 for x in rows),
                    "ms_mean": round(sum(x["ms"] for x in rows) / len(rows), 2),
                    "pure_black_pct_mean": round(sum(x["pure_black_pct"] for x in rows) / len(rows), 3),
                    "mean_luma_mean": round(sum(x["mean_luma"] for x in rows) / len(rows), 2),
                    "luma_stddev_mean": round(sum(x["luma_stddev"] for x in rows) / len(rows), 2),
                    "ocr_classes": [x["ocr_class"] for x in rows],
                    "ocr_exact": sum(1 for x in rows if x["ocr_class"] == "exact"),
                    "ocr_partial": sum(1 for x in rows if x["ocr_class"] == "partial"),
                    "ocr_raw": [x["ocr"] for x in rows]}
        report["summary"] = {"pw_renderfullcontent": agg("pw_renderfullcontent"),
                             "pw_clientonly": agg("pw_clientonly"),
                             "dxgi_region": agg("dxgi_region")}
        (out / "foreign-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        print(json.dumps({"summary": report["summary"], "window": report["window"],
                          "negative_controls": {k: v.get("class", v) for k, v in neg.items()}}, ensure_ascii=False))
        return 0
    finally:
        # kill the window-owning notepad process tree (and the launcher if different)
        for p_ in {win_pid, launcher_pid} - {0}:
            try:
                subprocess.run(["taskkill", "/PID", str(p_), "/T", "/F"], capture_output=True, timeout=15)
            except Exception:
                pass
        try: proc.kill()
        except Exception: pass
        try: txt_path.unlink(missing_ok=True)
        except Exception: pass


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-663 foreign-window (notepad.exe) capture probe")
    ap.add_argument("--out", required=True)
    ap.add_argument("--frames", type=int, default=3)
    ap.add_argument("--occlude", action="store_true")
    ap.add_argument("--occlude-frames", type=int, default=2)
    ap.add_argument("--tesseract", default=None)
    a = ap.parse_args(argv)
    return run_live(a)


if __name__ == "__main__":
    raise SystemExit(main())
