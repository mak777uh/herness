#!/usr/bin/env python
"""T-627 PILOT-SENSOR — first end-to-end mini pilot on an OWN temp Tk window (520x160).

Pipeline (all in memory, full frames are NEVER written to disk):
  1. own Tk window 520x160 at a known screen position: Label "Export saved. Invoice 2026." + Button "Save"
     (light theme; displayed by a child process or in-process; position known from the requested geometry).
  2. capture: DXGI via dxcam (temp venv of T-624: %TEMP%\\av-dxcam-t624\\venv\\Scripts\\python.exe,
     dxcam.create(output_idx=0, processor_backend="numpy").grab(region=window rect)); if dxcam is not
     importable -> honest fallback PrintWindow(PW_RENDERFULLCONTENT) of OUR hwnd, flagged in the report.
     DXGI grabs the composited desktop region around our window: it is kept IN MEMORY only.
  3. tile diff on the packed RGB24 bytes between consecutive frames using
     tools.av_shell_capture.tile_diff / coalesce_tiles (tile size 16 px, gap 1 tile) → changed tiles →
     changed ROI rectangle(s) + margin.
  4. OCR ONLY the changed ROI(s) with portable Tesseract (default %TEMP%\\dsh-t592-ocr\\portable\\tesseract.exe,
     overridable by env AV_PILOT_TESSERACT or --tesseract), --psm 6, image passed as a temp PNG of the ROI
     only (never the full frame).
  5. incremental events JSONL line per frame: {"ts", "frame", "changed_tiles", "rois": [{"rect", "ocr_text", "ms"}]}.
  6. text visualization through tools.av_screen_terminal.render_screen / render_delta on a tiny state model
     built from the OCR observations.
  7. at frame N the Label text is changed programmatically (Invoice 2026 → Invoice 2027); the pilot checks
     whether OCR of the changed ROI sees the new word, and records capture/ocr/event timing.

CLI:  python -B tools/av_shell_pilot.py --out <dir> [--frames 3] [--tile 16] [--margin 6] [--capture auto|dxgi|printwindow]
      [--dxcam-python <path>] [--tesseract <path>] [--no-mutation] [--keep-json]
Pure-stdlib helpers (pack_rgb_rows, tile_rects, rois_from_tiles, changed_roi_crop, merge_observation_state,
measure_text, event_line, summary_metrics, render_state) are importable for offline unit tests.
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
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SCHEMA = "agentview.shell-pilot.v1"
TITLE = "AV shell pilot"
LABEL_OLD = "Export saved. Invoice 2026."
LABEL_NEW = "Export saved. Invoice 2027."
BUTTON = "Save"
WIN_W, WIN_H = 520, 160
WIN_X, WIN_Y = 100, 100
BG, FG = "#f4f4f4", "#101010"
BTN_BG = "#e1e1e1"
DEFAULT_TESS = Path(os.environ.get("TEMP", "")) / "dsh-t592-ocr" / "portable" / "tesseract.exe"
DEFAULT_DXCAM_PY = Path(os.environ.get("TEMP", "")) / "av-dxcam-t624" / "venv" / "Scripts" / "python.exe"

# =========================================================================== pure stdlib helpers
def pack_rgb24(image: Any, w: int | None = None, h: int | None = None) -> bytes:
    """Pack an image into packed RGB24 bytes.  Accepts:
      * bytes/bytearray/memoryview already RGB24 (len w*h*3);
      * numpy-like 2D list/array of rows [[r,g,b],...] (H x W x 3), or a PIL-like object with tobytes()
        and .mode in ('RGB','BGRX','RGBA','L')."""
    if isinstance(image, (bytes, bytearray, memoryview)):
        return bytes(image)
    if hasattr(image, "tobytes") and hasattr(image, "mode"):
        mode = image.mode
        raw = image.tobytes()
        if mode == "RGB":
            return raw
        if mode == "BGRX":
            out = bytearray(len(raw) // 4 * 3); i = 0
            for p in range(0, len(raw), 4):
                out[i] = raw[p + 2]; out[i + 1] = raw[p + 1]; out[i + 2] = raw[p]; i += 3
            return bytes(out)
        raise ValueError(f"unsupported image mode {mode!r}")
    try:
        import numpy as np  # type: ignore
        if isinstance(image, np.ndarray):
            if image.ndim == 3 and image.shape[2] >= 3:
                return np.ascontiguousarray(image[:, :, :3]).astype("uint8", copy=False).tobytes()
    except Exception:
        pass
    out = bytearray()
    for row in image:  # list of rows of [r,g,b]
        for px in row:
            out += bytes(px[:3])
    return bytes(out)


def _clip_rect_to_frame(x: int, y: int, w: int, h: int, width: int, height: int) -> list[int] | None:
    """Find true visible intersection with frame; None if no positive area (T-642).

    Tuple coordinates are tile grid positions; a negative index covers pixels
    before zero only when the tile spans into the visible frame (e.g. tile 32,
    tx=-1, frame 50 gives x in [-32,0), no area; unlike a rounded origin).
    Dict origins can extend past zero within their own width/height.
    """
    if width <= 0 or height <= 0:
        return None
    x0 = max(0, x); y0 = max(0, y)
    x1 = min(width, x + w); y1 = min(height, y + h)
    if x1 <= x0 or y1 <= y0:
        return None
    return [x0, y0, x1 - x0, y1 - y0]


def tile_rects(changed: list[Any], tile: int, width: int, height: int) -> list[list[int]]:
    """Changed tiles (coords (tx,ty) or dicts {x,y,w,h}) -> pixel rects [x,y,w,h] clipped to the frame."""
    rects = []
    for c in changed:
        if isinstance(c, dict):
            x, y, w, h = int(c.get("x", 0)), int(c.get("y", 0)), int(c.get("w", tile)), int(c.get("h", tile))
        else:
            tx, ty = int(c[0]), int(c[1]); x, y, w, h = tx * tile, ty * tile, tile, tile
        clipped = _clip_rect_to_frame(x, y, w, h, width, height)
        if clipped is not None:
            rects.append(clipped)
    return rects


def expand_rect(rect: list[int], margin: int, width: int, height: int) -> list[int]:
    x, y, w, h = rect
    x0 = max(0, x - margin); y0 = max(0, y - margin)
    x1 = min(width, x + w + margin); y1 = min(height, y + h + margin)
    return [x0, y0, max(0, x1 - x0), max(0, y1 - y0)]


def rois_from_tiles(changed: list[Any], tile: int, width: int, height: int, margin: int = 6) -> list[list[int]]:
    """Changed tiles -> ROI rects [x,y,w,h] with margin around each changed tile (clipped to frame).
    Each changed tile becomes one ROI; callers may merge further with merge_rois."""
    out = []
    for r in tile_rects(changed, tile, width, height):
        out.append(expand_rect(r, margin, width, height))
    return out


def merge_neighbor_rois(rects: list[list[int]], gap: int = 2) -> list[list[int]]:
    """Merge ROIs whose rects touch or are within ``gap`` pixels (one pass, repeated until stable)."""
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
                    x0 = min(a[0], b[0]); y0 = min(a[1], b[1])
                    x1 = max(a[0] + a[2], b[0] + b[2]); y1 = max(a[1] + a[3], b[1] + b[3])
                    a = [x0, y0, x1 - x0, y1 - y0]; cur.pop(j); j = 0; changed = True
                else:
                    j += 1
            out.append(a)
        cur = out
    return sorted(cur, key=lambda r: (r[1], r[0]))


def text_line_roi(rect: list[int], margin: int, width: int, height: int) -> list[int]:
    """ROI for a changed thin text tile: full window width, vertical band = rect ± margin (Tesseract needs the
    whole line, not just the changed digits).  For tall non-text changes keep the rect with margins."""
    x, y, w, h = rect
    if h <= 48:
        return [0, max(0, y - margin), width, min(height, y + h + margin) - max(0, y - margin)]
    return expand_rect(rect, margin, width, height)


def crop_rgb24(rgb24: bytes, width: int, height: int, rect: list[int]) -> bytes:
    """Crop packed RGB24 (width x height) to rect [x,y,w,h] -> packed RGB24 bytes (pure)."""
    if len(rgb24) != width * height * 3:
        raise ValueError(f"packed size mismatch: {len(rgb24)} != {width}*{height}*3")
    x, y, w, h = [int(v) for v in rect]
    if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > width or y + h > height:
        raise ValueError(f"rect out of bounds: {rect} in {width}x{height}")
    stride = width * 3
    return b"".join(rgb24[(y + dy) * stride + x * 3:(y + dy) * stride + (x + w) * 3] for dy in range(h))


def rgb24_to_rows(rgb24: bytes, width: int, height: int) -> list[list[int]]:
    """Packed RGB24 -> list of rows of 0/255 grey ints (simple luma, no numpy)."""
    stride = width * 3
    rows = []
    for yy in range(height):
        base = yy * stride
        row = []
        for xx in range(width):
            r = rgb24[base + xx * 3]; g = rgb24[base + xx * 3 + 1]; b = rgb24[base + xx * 3 + 2]
            row.append((r * 299 + g * 587 + b * 114) // 1000)
        rows.append(row)
    return rows


def measure_text(reference: str, hypothesis: str) -> dict[str, Any]:
    """CER / hit-rate of OCR text against the expected string (whitespace-normalised, case-insensitive)."""
    def lev(a: str, b: str) -> int:
        if a == b: return 0
        if not a: return len(b)
        if not b: return len(a)
        prev = list(range(len(b) + 1))
        for i, ca in enumerate(a, 1):
            cur = [i] + [0] * len(b)
            for j, cb in enumerate(b, 1):
                cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
            prev = cur
        return prev[-1]
    norm = lambda s: " ".join(str(s or "").split()).strip().lower()
    a, b = norm(reference), norm(hypothesis)
    ed = lev(a, b)
    return {"reference": reference, "hypothesis": hypothesis, "normalized_equal": a == b, "edit_distance": ed,
            "cer": round(ed / max(1, len(a)), 4), "hit_rate": round(max(0.0, 1.0 - ed / max(1, len(a))), 4)}


def ocr_matches_expected(text: str, expected: str) -> bool:
    """Lenient contains-check: the expected text (whitespace-normalised, lower) appears in OCR text."""
    n = lambda s: " ".join(str(s or "").split()).lower()
    return n(expected) in n(text)


def event_line(ts_ms: float, frame: int, changed_tiles: list[Any], rois: list[dict[str, Any]]) -> dict[str, Any]:
    """Build one incremental JSONL event line {ts, frame, changed_tiles, rois}."""
    return {"ts": ts_ms, "frame": frame, "changed_tiles": changed_tiles,
            "rois": [{"rect": r.get("rect"), "ocr_text": r.get("ocr_text", ""), "ms": r.get("ms")} for r in rois]}


def merge_observation_state(prev: dict[str, Any] | None, frame: int, rois: list[dict[str, Any]], *, screen_w: int, screen_h: int) -> dict[str, Any]:
    """Tiny screen-state reducer for the terminal renderer: each ROI carries its id (roi index),
    rect_px, text, source 'ocr', conf (1.0 if text non-empty else 0.0), enabled True.  New observation
    replaces the ROI id it overlaps most; untouched elements stay.  Returns {'rev', 'elements': {eid: ...}}."""
    state = {"rev": frame + 1, "elements": {k: dict(v) for k, v in (prev or {}).get("elements", {}).items()}, "opaque_count": 0}
    for i, r in enumerate(rois):
        rect = list(r.get("rect") or [0, 0, 0, 0]); text = str(r.get("ocr_text") or "")
        eid = f"roi-{i}"
        # overlap with an existing element -> keep its id
        best = None
        for k, e in state["elements"].items():
            ex, ey, ew, eh = e["rect_px"]; x, y, w, h = rect
            ix = max(0, min(ex + ew, x + w) - max(ex, x)); iy = max(0, min(ey + eh, y + h) - max(ey, y))
            inter = ix * iy
            if inter > 0 and (best is None or inter > best[0]):
                best = (inter, k)
        if best is not None:
            eid = best[1]
        clean = "".join(ch if (ch.isprintable() and ch not in "\r\n") else " " for ch in text).strip() or "?"
        state["elements"][eid] = {"eid": eid, "role": "text", "rect_px": rect, "text": clean, "source": "ocr_simulated",
                                  "conf": 1.0 if clean != "?" else 0.0, "enabled": True}
    return state


def render_state(state: dict[str, Any]) -> str:
    """Text projection through tools.av_screen_terminal.render_screen (state shaped for it)."""
    from tools import av_screen_terminal as term  # noqa: E402
    st = {"rev": int(state.get("rev", 1)), "elements": {k: dict(v) for k, v in state.get("elements", {}).items()}, "cursor": "-", "focus": "-", "opaque_count": int(state.get("opaque_count", 0)), "simulated": True}
    return term.render_screen(st)


def render_state_delta(prev: dict[str, Any] | None, new: dict[str, Any]) -> str:
    from tools import av_screen_terminal as term  # noqa: E402
    def mk(s):
        return {"rev": int(s.get("rev", 1)), "elements": {k: dict(v) for k, v in s.get("elements", {}).items()}, "cursor": "-", "focus": "-", "opaque_count": int(s.get("opaque_count", 0)), "simulated": True}
    if prev is None:
        return render_state(new)
    return term.render_delta(mk(prev), mk(new))


def summary_metrics(events: list[dict[str, Any]], expected_old: str, expected_new: str) -> dict[str, Any]:
    """Summarise pilot events: frames, changed frame count, whether the new text was seen in an ROI after
    the mutation, capture/ocr ms statistics, event latency (ts delta from the frame with the new text)."""
    rois = [r for e in events for r in e.get("rois", [])]
    texts = [str(r.get("ocr_text") or "") for r in rois]
    old_hits = sum(1 for t in texts if ocr_matches_expected(t, expected_old))
    new_hits = sum(1 for t in texts if ocr_matches_expected(t, expected_new))
    changed_frames = [e["frame"] for e in events if e.get("changed_tiles")]
    ocr_ms = [r.get("ms") for r in rois if isinstance(r.get("ms"), (int, float))]
    cap = [e.get("capture_ms") for e in events if isinstance(e.get("capture_ms"), (int, float))]
    lat = [e.get("event_ms") for e in events if isinstance(e.get("event_ms"), (int, float))]
    return {"frames": len(events), "changed_frames": changed_frames, "roi_observations": len(rois), "ocr_texts": texts,
            "old_text_roi_hits": old_hits, "new_text_roi_hits": new_hits, "new_text_seen": new_hits > 0,
            "ocr_ms_mean": round(sum(ocr_ms) / len(ocr_ms), 2) if ocr_ms else None,
            "capture_ms_mean": round(sum(cap) / len(cap), 2) if cap else None,
            "event_ms_mean": round(sum(lat) / len(lat), 2) if lat else None,
            "event_ms_max": round(max(lat), 2) if lat else None}


# =========================================================================== Tk child (own window)
def _tk_child(out: str, family: str, size: int, frames: int, interval: float) -> None:
    """Show own Tk window 520x160 at (100,100); write a state json; change the label on frame N."""
    import tkinter as tk
    state = {"title": TITLE, "x": WIN_X, "y": WIN_Y, "w": WIN_W, "h": WIN_H, "frame": 0, "label": LABEL_OLD, "font": [family, size]}
    root = tk.Tk()
    root.title(TITLE)
    root.geometry(f"{WIN_W}x{WIN_H}+{WIN_X}+{WIN_Y}")
    root.resizable(False, False)
    root.configure(bg=BG)
    lbl = tk.Label(root, text=LABEL_OLD, bg=BG, fg=FG, font=(family, size))
    lbl.place(x=20, y=20)
    btn = tk.Label(root, text=BUTTON, bg=BTN_BG, fg=FG, font=(family, size))
    btn.place(x=20, y=70)
    root.update_idletasks(); root.deiconify(); root.update()
    def publish():
        Path(out).write_text(json.dumps(state), encoding="utf-8")
    t0 = time.time()
    publish()
    frame = 0
    root.after(int(interval * 1000), lambda: None)
    root.mainloop()



# =========================================================================== GDI capture fallback + conversions
def _capture_gdi_client(hwnd: int, w: int, h: int) -> bytes:
    """Fallback capture: PrintWindow(PW_RENDERFULLCONTENT) of our hwnd client area -> packed RGB24 bytes."""
    u = C.WinDLL("user32", use_last_error=True); g = C.WinDLL("gdi32", use_last_error=True)
    u.PrintWindow.argtypes = [C.c_void_p, C.c_void_p, C.c_uint]; u.PrintWindow.restype = C.c_int
    u.GetDC.argtypes = [C.c_void_p]; u.GetDC.restype = C.c_void_p
    u.ReleaseDC.argtypes = [C.c_void_p, C.c_void_p]; u.ReleaseDC.restype = C.c_int
    g.CreateCompatibleDC.argtypes = [C.c_void_p]; g.CreateCompatibleDC.restype = C.c_void_p
    g.DeleteDC.argtypes = [C.c_void_p]; g.DeleteDC.restype = C.c_int
    g.CreateDIBSection.argtypes = [C.c_void_p, C.c_void_p, C.c_uint, C.POINTER(C.c_void_p), C.c_void_p, C.c_uint]; g.CreateDIBSection.restype = C.c_void_p
    g.SelectObject.argtypes = [C.c_void_p, C.c_void_p]; g.SelectObject.restype = C.c_void_p
    g.DeleteObject.argtypes = [C.c_void_p]; g.DeleteObject.restype = C.c_int
    g.GdiFlush.restype = C.c_int
    class BI(C.Structure):
        _fields_ = [("biSize", C.c_uint32), ("biWidth", C.c_int32), ("biHeight", C.c_int32), ("biPlanes", C.c_uint16), ("biBitCount", C.c_uint16), ("biCompression", C.c_uint32), ("biSizeImage", C.c_uint32), ("biXPelsPerMeter", C.c_int32), ("biYPelsPerMeter", C.c_int32), ("biClrUsed", C.c_uint32), ("biClrImportant", C.c_uint32)]
    bmi = BI(); bmi.biSize = C.sizeof(BI); bmi.biWidth = w; bmi.biHeight = -h; bmi.biPlanes = 1; bmi.biBitCount = 32; bmi.biCompression = 0
    src = u.GetDC(C.c_void_p(hwnd)); mem = None; bmp = None
    try:
        mem = g.CreateCompatibleDC(C.c_void_p(src)); bits = C.c_void_p()
        bmp = g.CreateDIBSection(C.c_void_p(src), C.byref(bmi), 0, C.byref(bits), None, 0)
        g.SelectObject(C.c_void_p(mem), C.c_void_p(bmp))
        ok = bool(u.PrintWindow(C.c_void_p(hwnd), C.c_void_p(mem), 2))
        g.GdiFlush()
        if not ok:
            raise RuntimeError("PrintWindow returned 0")
        raw = C.string_at(bits, w * h * 4)
        out = bytearray(w * h * 3); i = 0
        for p in range(0, len(raw), 4):
            out[i] = raw[p + 2]; out[i + 1] = raw[p + 1]; out[i + 2] = raw[p]; i += 3
        return bytes(out)
    finally:
        if bmp: g.DeleteObject(C.c_void_p(bmp))
        if mem: g.DeleteDC(C.c_void_p(mem))
        if src: u.ReleaseDC(C.c_void_p(hwnd), C.c_void_p(src))


def _rgb24_to_png(rgb24: bytes, width: int, height: int, path: str) -> None:
    """PIL is optional here: if present save PNG; otherwise write a tiny PPM and let caller convert."""
    try:
        from PIL import Image  # type: ignore
        Image.frombytes("RGB", (width, height), rgb24).save(path, format="PNG")
    except Exception:
        ppm = path[:-4] + ".ppm"
        with open(ppm, "wb") as f:
            f.write(b"P6\n%d %d\n255\n" % (width, height) + rgb24)


def _to_packed(numpy_or_bytes: Any, w: int, h: int) -> bytes:
    import numpy as np  # type: ignore
    arr = np.asarray(numpy_or_bytes)
    if arr.ndim == 3 and arr.shape[2] >= 3:
        return np.ascontiguousarray(arr[:, :, :3]).astype("uint8", copy=False).tobytes()
    raise ValueError("unexpected frame shape")


def _dxcam_grab(region: list[int], w: int, h: int) -> tuple[bytes | None, str]:
    """Process-side helper: grab one frame via dxcam in the current interpreter (needs dxcam+numpy)."""
    try:
        import dxcam  # type: ignore
        cam = dxcam.create(output_idx=0, processor_backend="numpy")
        left, top, right, bottom = region
        f = cam.grab(region=(left, top, right, bottom))
        if f is None:
            return None, "DXGI returned None frame"
        return _to_packed(f, w, h), "dxgi-dxcam"
    except Exception as exc:
        return None, f"dxcam failed: {type(exc).__name__}: {exc}"


def _run_capture_worker(region: list[int], w: int, h: int, out_frames: str, n: int, interval: float) -> None:
    """Child (dxcam venv python): capture n frames into RAM, write a binary file of packed RGB24 (frames) +
    json meta.  Used when the pilot runs under a python without dxcam: the full frames stay in a temp file
    only for the duration of the run and are deleted afterwards (never in evidence)."""
    import numpy as np  # type: ignore
    import dxcam  # type: ignore
    cam = dxcam.create(output_idx=0, processor_backend="numpy")
    left, top, right, bottom = region
    frames = []
    meta = {"backend": "dxgi-dxcam", "region": region, "frames": 0, "nones": 0, "errors": []}
    t0 = time.perf_counter()
    while len(frames) < n and time.perf_counter() - t0 < max(10, n * interval * 4):
        try:
            f = cam.grab(region=(left, top, right, bottom))
        except Exception as exc:
            meta["errors"].append(f"{type(exc).__name__}: {exc}"); time.sleep(interval); continue
        if f is None:
            meta["nones"] += 1; time.sleep(interval * 0.5); continue
        frames.append(np.asarray(f)[:, :, :3].astype("uint8", copy=False))
        time.sleep(interval)
    meta["frames"] = len(frames)
    with open(out_frames, "wb") as fh:
        for fr in frames:
            fh.write(np.ascontiguousarray(fr).tobytes())
    Path(out_frames + ".json").write_text(json.dumps(meta), encoding="utf-8")


def _capture_stage(args: argparse.Namespace, region: list[int], w: int, h: int, tmpdir: str, n: int, interval: float) -> tuple[list[bytes], str, dict[str, Any]]:
    """Get n frames (packed RGB24, in memory).  Returns (frames, backend, meta).
    Order: explicit --capture printwindow -> GDI of own hwnd; auto/dxgi -> try dxcam in this interpreter,
    then the T-624 dxcam venv worker (frames passed via a temp file that is deleted), else GDI fallback."""
    import numpy as np  # type: ignore
    if args.capture == "printwindow":
        return [], "printwindow", {"note": "forced printwindow; pass --hwnd via child mode"}
    # in-process dxcam
    try:
        import dxcam  # type: ignore
        cam = dxcam.create(output_idx=0, processor_backend="numpy")
        frames = []
        meta = {"backend": "dxgi-dxcam", "region": region, "nones": 0, "errors": []}
        t0 = time.perf_counter()
        while len(frames) < n and time.perf_counter() - t0 < max(10, n * interval * 4 + 5):
            f = cam.grab(region=(region[0], region[1], region[2], region[3]))
            if f is None:
                meta["nones"] += 1; time.sleep(interval * 0.5); continue
            frames.append(np.ascontiguousarray(np.asarray(f)[:, :, :3]).astype("uint8", copy=False).tobytes())
            time.sleep(interval)
        meta["frames"] = len(frames)
        return frames, "dxgi-dxcam", meta
    except Exception as exc:
        inproc_err = f"{type(exc).__name__}: {exc}"
    # dxcam venv worker
    py = args.dxcam_python or str(DEFAULT_DXCAM_PY)
    if Path(py).is_file():
        frames_path = os.path.join(tmpdir, "pilot_frames.bin")
        proc = subprocess.run([py, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--capture-worker", "--region", ",".join(str(v) for v in region), "--w", str(w), "--h", str(h), "--frames-file", frames_path, "--n", str(n), "--interval", str(interval)],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=max(30, int(n * interval * 6 + 20)))
        if proc.returncode == 0 and Path(frames_path).is_file():
            raw = Path(frames_path).read_bytes()
            meta = json.loads(Path(frames_path + ".json").read_text(encoding="utf-8")) if Path(frames_path + ".json").is_file() else {"backend": "dxgi-dxcam"}
            try:
                os.remove(frames_path)
                if Path(frames_path + ".json").is_file(): os.remove(frames_path + ".json")
            except OSError:
                pass
            frames = [raw[i:i + w * h * 3] for i in range(0, len(raw), w * h * 3)]
            meta["inproc_error"] = inproc_err
            return frames, "dxgi-dxcam-venv", meta
        fallback_err = (proc.stderr or proc.stdout or "")[-200:]
    else:
        fallback_err = f"dxcam worker python missing ({py})"
    meta = {"inproc_error": inproc_err, "worker_error": fallback_err}
    return [], "printwindow", meta


def _child_loop(args: argparse.Namespace) -> int:
    """Child process: own Tk window + capture + tile diff + ROI OCR + event jsonl, prints one JSON summary."""
    import tkinter as tk
    import numpy as np  # type: ignore
    from tools import av_shell_capture as cap  # noqa: E402
    root = tk.Tk()
    try:
        from tools import av_ocr_env as _oe  # noqa: F401
    except Exception:
        pass
    out_dir = Path(args.out); out_dir.mkdir(parents=True, exist_ok=True)
    root.title(TITLE)
    root.geometry(f"{WIN_W}x{WIN_H}+{WIN_X}+{WIN_Y}")
    root.resizable(False, False)
    root.configure(bg=BG)
    fam, size = "Segoe UI", 11
    lbl = tk.Label(root, text=LABEL_OLD, bg=BG, fg=FG, font=(fam, size)); lbl.place(x=20, y=20)
    btn = tk.Label(root, text=BUTTON, bg=BTN_BG, fg=FG, font=(fam, size)); btn.place(x=20, y=70)
    root.update_idletasks(); root.deiconify()
    for _ in range(5):
        root.update_idletasks(); root.update(); time.sleep(0.03)
    root.update()
    w, h = root.winfo_width(), root.winfo_height()
    rootx, rooty = root.winfo_rootx(), root.winfo_rooty()  # client origin on screen
    hwnd = int(root.winfo_id())
    region = [rootx, rooty, rootx + w, rooty + h]
    tile = args.tile; margin = args.margin
    frames_needed = args.frames + 1  # baseline + N frames; mutation after frame N/2
    mut_at = max(1, args.frames // 2 + 1)
    tess = args.tesseract or str(DEFAULT_TESS)
    if not Path(tess).is_file():
        import shutil
        w2 = shutil.which("tesseract")
        if w2: tess = w2
    env_tess = dict(os.environ, TESSDATA_PREFIX=str(Path(tess).parent / "tessdata"))
    events: list[dict[str, Any]] = []
    texts_terms: list[str] = []
    prev_rgb: bytes | None = None
    state = None
    tj: dict[str, Any] = {"window": {"title": TITLE, "x": rootx, "y": rooty, "w": w, "h": h, "hwnd": hwnd, "font": [fam, size], "label_old": LABEL_OLD, "label_new": LABEL_NEW, "button": BUTTON},
                          "capture": args.capture, "tile": tile, "margin": margin, "mutation_at_frame": mut_at, "tesseract": tess,
                          "full_frames_saved": False, "ocr_pngs": []}
    timings = {"capture_ms": [], "diff_ms": [], "ocr_ms": [], "total_ms": []}
    mut_ts = None
    new_seen_at = None
    backend = None
    cap_meta = {}
    tmpdir = None
    if args.capture == "auto":
        # try in-process dxcam, else worker venv, else GDI
        try:
            import dxcam as _dx  # noqa: F401
            use_inproc = True
        except Exception:
            use_inproc = False
        frames_rgb: list[bytes] = []
        if use_inproc:
            import dxcam  # type: ignore
            cam = dxcam.create(output_idx=0, processor_backend="numpy")
            meta = {"backend": "dxgi-dxcam", "region": region, "nones": 0, "errors": []}
            n = args.frames
            # Extra baseline frame: the very first Desktop-Duplication frame on this hybrid GPU shows the window
            # without DWM composition (different edge blending), a second grab of the same baseline is stable;
            # comparing frame 1 against it avoids that transient and keeps the delta to the real change.
            while len(frames_rgb) < n and True:
                if len(frames_rgb) == mut_at and lbl.cget("text") != LABEL_NEW and args.mutate:
                    # programmatic mutation of the label text; a topmost toggle on OUR OWN window forces DWM to
                    # repaint it now so the next Desktop-Duplication frame contains the new text
                    # Desktop Duplication first shows our plain Tk window uncomposited; toggling topmost makes
                    # DWM present it.  Capture the composited window with the OLD text as the new baseline,
                    # then mutate the label; the next grab is the changed frame.
                    root.wm_attributes("-topmost", 1); root.update(); time.sleep(0.05)
                    root.wm_attributes("-topmost", 0); root.update(); time.sleep(0.12); root.update()
                    f0 = cam.grab(region=(region[0], region[1], region[2], region[3]), new_frame_only=True)
                    if f0 is not None:
                        frames_rgb.append(np.ascontiguousarray(np.asarray(f0)[:, :, :3]).astype("uint8", copy=False).tobytes())
                        timings["capture_ms"].append(0.0)
                    time.sleep(args.interval)
                    lbl.configure(text=LABEL_NEW); root.update_idletasks(); root.update(); time.sleep(0.06)
                    mut_ts = time.time()
                root.update_idletasks(); root.update()
                t = time.perf_counter_ns(); f = cam.grab(region=(region[0], region[1], region[2], region[3]), new_frame_only=True); dt = (time.perf_counter_ns() - t) / 1e6
                if f is None:
                    meta["nones"] += 1; time.sleep(args.interval * 0.5); continue
                frames_rgb.append(np.ascontiguousarray(np.asarray(f)[:, :, :3]).astype("uint8", copy=False).tobytes())
                timings["capture_ms"].append(dt)
                time.sleep(args.interval)
                if len(frames_rgb) > 200: break
            meta["frames"] = len(frames_rgb); backend = "dxgi-dxcam"; cap_meta = meta
        else:
            py = args.dxcam_python or str(DEFAULT_DXCAM_PY)
            frames_rgb = []; backend = None
            venv_err = "venv python missing"
            if Path(py).is_file():
                import tempfile
                tmpdir = tempfile.mkdtemp(prefix="avpilot-")
                frames_path = os.path.join(tmpdir, "pilot_frames.bin")
                proc = subprocess.run([py, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--capture-worker", "--region", ",".join(str(v) for v in region), "--w", str(w), "--h", str(h), "--frames-file", frames_path, "--n", str(args.frames), "--interval", str(args.interval)],
                                      capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=args.frames * 3 + 25)
                if proc.returncode == 0 and Path(frames_path).is_file():
                    raw = Path(frames_path).read_bytes(); cap_meta = json.loads(Path(frames_path + ".json").read_text(encoding="utf-8")) if Path(frames_path + ".json").is_file() else {"backend": "dxgi-dxcam"}
                    for pth in (frames_path, frames_path + ".json"):
                        try: os.remove(pth)
                        except OSError: pass
                    step = w * h * 3
                    frames_rgb = [raw[i:i + step] for i in range(0, len(raw), step)]
                    backend = "dxgi-dxcam-venv"
                else:
                    venv_err = (proc.stderr or proc.stdout or "")[-200:]
            if not frames_rgb:
                # honest fallback: PrintWindow of our own hwnd
                backend = "printwindow-fallback"
                cap_meta = {"fallback_reason": venv_err}
                n = args.frames
                for k in range(n):
                    if k == mut_at and args.mutate:
                        lbl.configure(text=LABEL_NEW); root.update(); mut_ts = time.time()
                    root.update_idletasks(); root.update(); time.sleep(args.interval)
                    t = time.perf_counter_ns(); rgb = _capture_gdi_client(root.winfo_id(), w, h); dt = (time.perf_counter_ns() - t) / 1e6
                    timings["capture_ms"].append(dt); frames_rgb.append(rgb)
        # process frames in memory
        for fi, rgb in enumerate(frames_rgb):
            t0 = time.perf_counter_ns()
            if prev_rgb is None:
                changed = []
            else:
                td = time.perf_counter_ns()
                changed = cap.tile_diff(prev_rgb, rgb, w, h, tile)
                cd = cap.coalesce_tiles(changed, w, h, gap=1)
                timings["diff_ms"].append((time.perf_counter_ns() - td) / 1e6)
            prev_rgb = rgb
            rois = []
            if changed:
                rects = []
                for c in cd:
                    if isinstance(c, dict):
                        x, y, ww, hh = int(c["x"]), int(c["y"]), int(c["w"]), int(c["h"])
                    else:
                        x, y, ww, hh = int(c[0]), int(c[1]), tile, tile
                    rects.append(expand_rect([x, y, ww, hh], margin, w, h))
                rects = merge_neighbor_rois(rects, gap=2)
                rects = merge_neighbor_rois([text_line_roi(r, margin, w, h) for r in rects], gap=2)
                for ri, rect in enumerate(rects):
                    crop = crop_rgb24(rgb, w, h, rect)
                    png = os.path.join(args.out, f"roi_f{fi}_{ri}.png")
                    _rgb24_to_png(crop, rect[2], rect[3], png)
                    tj["ocr_pngs"].append(png)
                    t = time.perf_counter_ns()
                    try:
                        proc = subprocess.run([tess, png, "stdout", "-l", "eng", "--oem", "3", "--psm", args.ocr_psm], capture_output=True, timeout=60, env=env_tess, stdin=subprocess.DEVNULL)
                        text = proc.stdout.decode("utf-8", "replace").strip()
                    except Exception as exc:
                        text = f"OCR_ERROR {type(exc).__name__}: {exc}"
                    ms = (time.perf_counter_ns() - t) / 1e6
                    timings["ocr_ms"].append(ms)
                    rois.append({"rect": rect, "ocr_text": text, "ms": round(ms, 2)})
                    if ocr_matches_expected(text, LABEL_NEW) and new_seen_at is None:
                        new_seen_at = fi
                state = merge_observation_state(state, fi, rois, screen_w=w, screen_h=h)
                try:
                    render_state(state)
                except Exception:
                    pass
            if changed and os.environ.get("AV_PILOT_DEBUG_FRAME"):
                _rgb24_to_png(rgb, w, h, os.environ["AV_PILOT_DEBUG_FRAME"] + f"_{fi}.png")
            ev = event_line(time.time() * 1000.0, fi, [dict(c) if isinstance(c, dict) else list(c) for c in cd] if fi > 0 else [], rois)
            ev["capture_ms"] = round(timings["capture_ms"][fi] if fi < len(timings["capture_ms"]) else 0.0, 2)
            ev["event_ms"] = round(ev["ts"] - (mut_ts * 1000.0) if (fi >= mut_at and mut_ts is not None) else 0.0, 2) if fi >= mut_at and mut_ts is not None else None
            events.append(ev)
            timings["total_ms"].append(round((time.perf_counter_ns() - t0) / 1e6, 2))
            tj["ocr_pngs_saved"] = len(tj["ocr_pngs"])
        # write events + summary (no full frames)
        with open(os.path.join(args.out, "events.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
            for ev in events:
                fh.write(json.dumps(ev, ensure_ascii=False) + "\n")
        summ = summary_metrics(events, LABEL_OLD, LABEL_NEW)
        final_state = state or {"rev": 1, "elements": {}, "opaque_count": 0}
        tj.update({"backend": backend, "capture_meta": cap_meta, "events": events, "summary": summ,
                   "timings_ms": {k: (round(sum(v) / len(v), 2) if v else None) for k, v in timings.items()},
                   "window_rect_screen": region, "mut_ts_ms": mut_ts * 1000.0 if mut_ts else None,
                   "new_text_seen_at_frame": new_seen_at, "final_state": final_state,
                   "terminal_screen": render_state(final_state),
                   "frames_in_memory_only": len(frames_rgb)})
        Path(os.path.join(args.out, "pilot-report.json")).write_text(json.dumps(tj, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        print(json.dumps({"backend": backend, "summary": summ, "timings_ms": tj["timings_ms"], "report": os.path.join(args.out, "pilot-report.json")}, ensure_ascii=False))
        return 0
    else:
        # printwindow forced
        n = args.frames; frames_rgb = []
        for k in range(n):
            if k == mut_at and args.mutate:
                lbl.configure(text=LABEL_NEW); root.update(); mut_ts = time.time()
            root.update_idletasks(); root.update(); time.sleep(args.interval)
            t = time.perf_counter_ns(); rgb = _capture_gdi_client(root.winfo_id(), w, h); dt = (time.perf_counter_ns() - t) / 1e6
            timings["capture_ms"].append(dt); frames_rgb.append(rgb)
        prev_rgb = None; state = None; events = []; tj["ocr_pngs"] = []; backend = "printwindow"
        for fi, rgb in enumerate(frames_rgb):
            t0 = time.perf_counter_ns()
            if prev_rgb is None:
                changed = []
            else:
                td = time.perf_counter_ns()
                changed = cap.tile_diff(prev_rgb, rgb, w, h, tile)
                cd = cap.coalesce_tiles(changed, w, h, gap=1)
                timings["diff_ms"].append((time.perf_counter_ns() - td) / 1e6)
            prev_rgb = rgb
            rois = []
            if changed:
                rects = []
                for c in cd:
                    if isinstance(c, dict):
                        x, y, ww, hh = int(c["x"]), int(c["y"]), int(c["w"]), int(c["h"])
                    else:
                        x, y, ww, hh = int(c[0]), int(c[1]), tile, tile
                    rects.append(expand_rect([x, y, ww, hh], margin, w, h))
                rects = merge_neighbor_rois(rects, gap=2)
                rects = merge_neighbor_rois([text_line_roi(r, margin, w, h) for r in rects], gap=2)
                for ri, rect in enumerate(rects):
                    crop = crop_rgb24(rgb, w, h, rect)
                    png = os.path.join(args.out, f"roi_f{fi}_{ri}.png")
                    _rgb24_to_png(crop, rect[2], rect[3], png); tj["ocr_pngs"].append(png)
                    t = time.perf_counter_ns()
                    try:
                        proc = subprocess.run([tess, png, "stdout", "-l", "eng", "--oem", "3", "--psm", args.ocr_psm], capture_output=True, timeout=60, env=env_tess, stdin=subprocess.DEVNULL)
                        text = proc.stdout.decode("utf-8", "replace").strip()
                    except Exception as exc:
                        text = f"OCR_ERROR {type(exc).__name__}: {exc}"
                    ms = (time.perf_counter_ns() - t) / 1e6
                    timings["ocr_ms"].append(ms)
                    rois.append({"rect": rect, "ocr_text": text, "ms": round(ms, 2)})
                state = merge_observation_state(state, fi, rois, screen_w=w, screen_h=h)
            ev = event_line(time.time() * 1000.0, fi, [dict(c) if isinstance(c, dict) else list(c) for c in cd] if fi > 0 else [], rois)
            ev["capture_ms"] = round(timings["capture_ms"][fi], 2)
            ev["event_ms"] = round(ev["ts"] - mut_ts * 1000.0, 2) if (fi >= mut_at and mut_ts is not None) else None
            events.append(ev)
        with open(os.path.join(args.out, "events.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
            for ev in events:
                fh.write(json.dumps(ev, ensure_ascii=False) + "\n")
        summ = summary_metrics(events, LABEL_OLD, LABEL_NEW)
        tj.update({"backend": backend, "capture_meta": {}, "events": events, "summary": summ,
                   "timings_ms": {k: (round(sum(v) / len(v), 2) if v else None) for k, v in timings.items()},
                   "window_rect_screen": region, "final_state": state or {"rev": 1, "elements": {}, "opaque_count": 0},
                   "terminal_screen": render_state(state or {"rev": 1, "elements": {}, "opaque_count": 0}), "new_text_seen_at_frame": None})
        Path(os.path.join(args.out, "pilot-report.json")).write_text(json.dumps(tj, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        print(json.dumps({"backend": backend, "summary": summ, "timings_ms": tj["timings_ms"]}, ensure_ascii=False))
        return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-627 PILOT-SENSOR: own temp Tk window -> capture -> tile diff -> ROI OCR -> JSONL")
    ap.add_argument("--out", default="lab/tasks/T-627-evidence")
    ap.add_argument("--frames", type=int, default=3)
    ap.add_argument("--tile", type=int, default=16)
    ap.add_argument("--margin", type=int, default=30)
    ap.add_argument("--ocr-psm", default="6")
    ap.add_argument("--interval", type=float, default=0.25)
    ap.add_argument("--capture", choices=["auto", "dxgi", "printwindow"], default="auto")
    ap.add_argument("--dxcam-python", default=None)
    ap.add_argument("--tesseract", default=None)
    ap.add_argument("--no-mutation", dest="mutate", action="store_false"); ap.set_defaults(mutate=True)
    # internal child modes
    ap.add_argument("--child", action="store_true")
    ap.add_argument("--capture-worker", action="store_true"); ap.add_argument("--region", default=""); ap.add_argument("--w", type=int, default=0); ap.add_argument("--h", type=int, default=0)
    ap.add_argument("--frames-file", default=""); ap.add_argument("--n", type=int, default=0)
    a = ap.parse_args(argv)
    if a.capture_worker:
        _run_capture_worker([int(v) for v in a.region.split(",")], a.w, a.h, a.frames_file, a.n, a.interval)
        return 0
    if a.child:
        return _child_loop(a)
    # Parent: run the child (own Tk window in a separate process, so the terminal window of the test is not affected).
    proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--child", "--out", a.out, "--frames", str(a.frames), "--tile", str(a.tile), "--margin", str(a.margin), "--interval", str(a.interval), "--capture", a.capture]
                           + (["--dxcam-python", a.dxcam_python] if a.dxcam_python else []) + (["--tesseract", a.tesseract] if a.tesseract else []) + (["--no-mutation"] if not a.mutate else []),
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=max(120, a.frames * 3 + 90))
    sys.stdout.write(proc.stdout or "")
    sys.stderr.write((proc.stderr or "")[-2000:])
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
