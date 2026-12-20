#!/usr/bin/env python
"""T-625 EXP-GLYPH-TK — glyph atlas on REAL Tk pixels (own temp Tk window only, no other windows).

Flow (Windows only for the live pass; pure helpers importable anywhere):
  1. A child Python process shows ONE own Tk Toplevel 620x150, light theme, with a Label
     "Export saved. Invoice 2026." and a Button "Save" (family/size given; tk.Button's Windows
     default theme ignores bg, so widgets are created as flat tk.Label pairs which honour bg/fg and
     are pixel-equivalent to a button — see docs).
  2. The child captures its own client area with PrintWindow(PW_RENDERFULLCONTENT) into a DIB, saves
     `<font tag>.png` and prints the widget geometry (bboxes in client coordinates) as JSON.
  3. The parent decodes the captured PNG with the PIL-based atlas from T-618 (Segoe UI 10pt) —
     measured hit-rate for the cross-rasteriser hypothesis.
  4. Then builds an atlas from TK's own rendering of the alphabet (same Tk font: each glyph drawn
     with tk.Label on the same canvas background, captured by the same PrintWindow and segmented
     by column projections), decodes the widget rows with gap-based spaces, renders-and-verifies.
  5. Runs portable Tesseract (T-592 temp env if present) on the same PNG: text, hit-rate for the
     expected Label and Button strings, CER.

CLI:  python -B tools/av_glyph_tk_probe.py --out <dir> [--families "Segoe UI, TkFixedFont" --sizes 10 11 12]
"""
from __future__ import annotations

import argparse
import ctypes as C
import hashlib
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

SCHEMA = "agentview.glyph-tk-probe.v1"
TITLE = "AV glyph Tk probe"
LABEL = "Export saved. Invoice 2026."
BUTTON = "Save"
WIDTH, HEIGHT = 640, 150
PW_RENDERFULLCONTENT = 2
BG, FG = "#f4f4f4", "#101010"
FONT_CANDIDATES = ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/tahoma.ttf")
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,;:!?'\"-()[]/&%+=_@#"


# =========================================================================== pure helpers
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


def cer(reference: str, hypothesis: str) -> float:
    return round(levenshtein(reference, hypothesis) / max(1, len(reference)), 4)


def hl_ratio(reference: str, hypothesis: str) -> float:
    """Character-level hit-rate: 1 - CER (clamped to [0,1]) for the non-space reference."""
    r = str(reference or "").replace(" ", "")
    h = str(hypothesis or "").replace(" ", "").replace("?", "")
    return round(max(0.0, 1.0 - levenshtein(r, h) / max(1, len(r))), 4)


def container(box: list[int], shrink: int = 2) -> list[int]:
    """Inner text box from a widget bbox [x,y,w,h] in client coordinates (avoid the border)."""
    x, y, w, h = box
    return [x + shrink, y + shrink, max(1, w - 2 * shrink), max(1, h - 2 * shrink)]


def trim_rows(rows: list[list[int]], *, threshold: int = 160) -> tuple[int, int, int, int]:
    """Bounding box (x0, y0, x1, y1) of dark pixels (< threshold) in a binary-ish image rows; None-like if empty."""
    ys = [y for y, r in enumerate(rows) if any(v < threshold for v in r)]
    xs = [x for x, v in enumerate(zip(*rows)) if any(vv < threshold for vv in v)] if rows else []
    if not ys or not xs:
        return (0, 0, 0, 0)
    return (xs[0], ys[0], xs[-1] + 1, ys[-1] + 1)


def to_bitmap(rows: list[list[int]], threshold: int = 160) -> list[str]:
    """Binary rows ('1' for dark ink) from grey pixels."""
    return ["".join("1" if v < threshold else "0" for v in r) for r in rows]


def column_segments(bitmap: list[str]) -> list[tuple[int, int]]:
    if not bitmap:
        return []
    w = max(len(r) for r in bitmap)
    ink = [any(r[x] == "1" for r in bitmap) for x in range(w)]
    segs: list[tuple[int, int]] = []
    x = 0
    while x < w:
        if ink[x]:
            x0 = x
            while x < w and ink[x]:
                x += 1
            segs.append((x0, x))
        else:
            x += 1
    return segs


def normalize_glyph(bitmap: list[str]) -> list[str]:
    """Trim empty columns only: the vertical extent is preserved (Tk glyphs share a fixed line box,
    so bottom/top AA pixels are kept; trimming rows would drop them and break matching)."""
    if not bitmap:
        return []
    w = max(len(r) for r in bitmap)
    cols = [c for c in range(w) if any(r[c] == "1" for r in bitmap)]
    if not cols:
        return []
    return ["".join(r[c] for c in cols) for r in bitmap]


def trim_bottom(bitmap: list[str]) -> list[str]:
    """Remove all-zero rows from the bottom (top kept so baseline-aligned glyphs stay comparable)."""
    b = list(bitmap)
    while b and "1" not in b[-1]:
        b.pop()
    return b


def vertical_pad(bitmap: list[str], extra: int) -> list[str]:
    """Add ``extra`` all-zero rows at the bottom (both sides of a comparison get the same pad)."""
    if not bitmap or extra <= 0:
        return list(bitmap)
    w = len(bitmap[0])
    return list(bitmap) + ["0" * w] * extra


def glyph_key(bitmap: list[str]) -> str:
    n = normalize_glyph(bitmap)
    return f"{len(n[0]) if n else 0}x{len(n)}:" + hashlib.sha1("\n".join(n).encode("ascii")).hexdigest()[:12]


def hamming(a: list[str], b: list[str]) -> int:
    """Hamming distance over the common width/rows; differing heights add the unmatched rows' width."""
    if not a or not b or len(a[0]) != len(b[0]):
        return 10 ** 6 + abs(len(a) - len(b)) * 100
    h = min(len(a), len(b))
    d = sum(1 for y in range(h) for x, y2 in zip(a[y], b[y]) if x != y2)
    d += abs(len(a) - len(b)) * len(a[0])
    return d


class TkAtlas:
    """Atlas built from Tk-rendered glyph bitmaps (same code path the probe uses for decoding)."""

    def __init__(self, glyphs: dict[str, list[str]] | None = None):
        self.glyphs: dict[str, list[str]] = {}
        self.keys: dict[str, list[str]] = {}
        for ch, bmp in (glyphs or {}).items():
            self.add(ch, bmp)

    def __len__(self) -> int:
        return len(self.glyphs)

    def add(self, ch: str, bitmap: list[str]) -> None:
        n = trim_bottom(normalize_glyph(bitmap))
        while n and "1" not in n[0]:
            n = n[1:]  # drop top zero rows too (label crops include top margin; baselines differ slightly across fonts)
        if not n:
            return
        self.glyphs[ch] = n
        self.keys.setdefault(glyph_key(n), []).append(ch)

    def lookup(self, bitmap: list[str], max_dist: int = 8) -> tuple[str | None, int, str]:
        n = trim_bottom(normalize_glyph(bitmap))
        while n and "1" not in n[0]:
            n = n[1:]
        if not n:
            return None, 10 ** 6, "miss"
        k = glyph_key(n)
        if k in self.keys:
            return self.keys[k][0], 0, "exact"
        best = None
        for ch, g in self.glyphs.items():
            d = hamming(n, g)
            if d <= max_dist and (best is None or d < best[0] or (d == best[0] and ch < best[1])):
                best = (d, ch)
        if best is None:
            return None, 10 ** 6, "miss"
        return best[1], best[0], "near"


def decode_bitmap_line(bitmap: list[str], atlas: TkAtlas, *, space_gap: int = 4, max_dist: int = 8) -> dict[str, Any]:
    """Column-segment a binary line and decode with an atlas; spaces from gaps >= space_gap px."""
    segs = column_segments(bitmap)
    out: list[str] = []
    hits = exact = near = miss = 0
    prev = None
    details = []
    for i, (x0, x1) in enumerate(segs):
        if prev is not None and x0 - prev >= space_gap:
            out.append(" ")
        prev = x1
        crop = [r[x0:x1] for r in bitmap]
        ch, d, how = atlas.lookup(crop, max_dist=max_dist)
        if ch is None:
            miss += 1; out.append("?")
        else:
            hits += 1
            if how == "exact":
                exact += 1
            else:
                near += 1
            out.append(ch)
        details.append({"i": i, "x0": x0, "x1": x1, "char": ch, "dist": d, "how": how})
    return {"text": "".join(out), "hits": hits, "exact": exact, "near": near, "misses": miss, "segments": len(segs), "details": details}


def score_line(reference: str, decoded: str) -> dict[str, Any]:
    ref = reference.replace(" ", "")
    exp = len(ref)
    hyp = decoded.replace(" ", "").replace("?", "")
    ed = levenshtein(ref, hyp)
    return {"reference": reference, "decoded": decoded, "expected_glyphs": exp, "hits": max(0, exp - ed), "hit_rate": round(max(0.0, 1.0 - ed / max(1, exp)), 4),
            "cer": cer(reference, decoded), "char_accuracy": round(max(0.0, 1.0 - ed / max(1, exp)), 4)}


# =========================================================================== Pillow atlas (T-618) decoding of the PNG
def pil_atlas_decoders() -> dict[str, Any]:
    """Return {'decode': fn(rows, ...) -> dict} using tools.av_glyph_atlas (PIL Segoe UI 10pt)."""
    from tools import av_glyph_atlas as g  # noqa: E402
    font = next((f for f in FONT_CANDIDATES if Path(f).is_file()), None)
    if font is None:
        return {}
    atlas, meta = g.build_atlas(font, 10, charset=g.LATIN)
    return {"atlas": atlas, "meta": meta}


def decode_rows_with_pil(rows: list[list[int]], pil: dict[str, Any], *, threshold: int = 160, max_dist: int = 4) -> dict[str, Any]:
    """Decode a captured line rendered by Tk with the PIL Segoe UI 10pt atlas (cross-rasteriser test)."""
    from tools import av_glyph_atlas as g  # noqa: E402
    bmp = to_bitmap(rows, threshold)
    # crop to ink rows first to normalise vertical extent
    ys = [y for y, r in enumerate(bmp) if "1" in r]
    if not ys:
        return {"text": "", "hits": 0, "exact": 0, "near": 0, "misses": 0, "segments": 0}
    bmp = bmp[ys[0]:ys[-1] + 1]
    segs = g.segment_columns(bmp)
    atlas = pil["atlas"]
    out = []
    hits = exact = near = miss = 0
    prev = None
    for x0, x1 in segs:
        if prev is not None and x0 - prev >= 4:
            out.append(" ")
        prev = x1
        crop = g.normalize_bitmap([r[x0:x1] for r in bmp])
        ch, d, how = atlas.lookup(crop, max_distance=max_dist)
        if ch is None:
            miss += 1; out.append("?")
        else:
            hits += 1
            if how == "exact":
                exact += 1
            else:
                near += 1
            out.append(ch)
    return {"text": "".join(out), "hits": hits, "exact": exact, "near": near, "misses": miss, "segments": len(segs)}


# =========================================================================== Tk child process (own window only, PrintWindow)
def _capture(hwnd: int, w: int, h: int, Image):
    u = C.WinDLL("user32", use_last_error=True); g = C.WinDLL("gdi32", use_last_error=True)
    u.PrintWindow.argtypes = [C.c_void_p, C.c_void_p, C.c_uint]; u.PrintWindow.restype = C.c_int
    u.GetWindowDC.argtypes = [C.c_void_p]; u.GetWindowDC.restype = C.c_void_p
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
    src = u.GetWindowDC(C.c_void_p(hwnd)); mem = None; bmp = None
    try:
        mem = g.CreateCompatibleDC(C.c_void_p(src)); bits = C.c_void_p()
        bmp = g.CreateDIBSection(C.c_void_p(src), C.byref(bmi), 0, C.byref(bits), None, 0)
        if not (src and mem and bmp and bits):
            raise RuntimeError(f"GDI objects not created ({C.get_last_error()})")
        g.SelectObject(C.c_void_p(mem), C.c_void_p(bmp))
        ok = bool(u.PrintWindow(C.c_void_p(hwnd), C.c_void_p(mem), PW_RENDERFULLCONTENT))
        g.GdiFlush()
        if not ok:
            raise RuntimeError(f"PrintWindow returned 0 ({C.get_last_error()})")
        raw = C.string_at(bits, w * h * 4)
        return Image.frombuffer("RGB", (w, h), raw, "raw", "BGRX", 0, 1).copy()
    finally:
        if bmp: g.DeleteObject(C.c_void_p(bmp))
        if mem: g.DeleteDC(C.c_void_p(mem))
        if src: u.ReleaseDC(C.c_void_p(hwnd), C.c_void_p(src))


def _tk_font_spec(family: str, size: int) -> tuple[str, int]:
    return ("Segoe UI", size) if family == "Segoe UI" else ((family, size) if family != "TkFixedFont" else ("Courier New", size))


def run_child(out_dir: str, family: str, size: int) -> dict[str, Any]:
    """Child: draw Label + Button (flat tk.Label pairs) in own Tk window, capture its own client PNG."""
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    import tkinter as tk
    from PIL import Image
    font_spec = _tk_font_spec(family, size)
    root = tk.Tk()
    try:
        root.title(TITLE)
        root.geometry(f"{WIDTH}x{HEIGHT}+40+40")
        root.resizable(False, False)
        root.configure(bg=BG)
        f = tkfont = None
        try:
            tkfont = __import__("tkinter.font", fromlist=["Font"])
            f = tkfont.Font(family=font_spec[0], size=font_spec[1])
        except Exception:
            pass
        lbl = tk.Label(root, text=LABEL, bg=BG, fg=FG, font=font_spec)
        lbl.place(x=20, y=18)
        btn = tk.Label(root, text=BUTTON, bg=BG, fg=FG, font=font_spec)
        btn.place(x=20, y=70)
        root.update_idletasks()
        root.deiconify()
        for _ in range(6):
            root.update_idletasks(); root.update(); time.sleep(0.02)
        root.update()
        w, h = root.winfo_width(), root.winfo_height()
        hwnd = int(root.winfo_id())
        img = _capture(hwnd, w, h, Image)
        tag = f"{family.replace(' ', '_')}_{size}"
        png = out / f"tk_{tag}.png"
        img.save(png)
        info = {"family": family, "size": size, "actual_font_family": font_spec[0], "tk_actual": list(f.actual()) if f is not None else None,
                "png": str(png), "width": w, "height": h,
                "label_bbox": [lbl.winfo_x(), lbl.winfo_y(), lbl.winfo_width(), lbl.winfo_height()],
                "button_bbox": [btn.winfo_x(), btn.winfo_y(), btn.winfo_width(), btn.winfo_height()],
                "uniform": all(lo == hi for lo, hi in img.getextrema()), "tk_version": str(root.tk.call("info", "patchlevel"))}
        print(json.dumps(info, ensure_ascii=False))
        return info
    finally:
        try: root.destroy()
        except Exception: pass


def capture_tk_png(out_dir: str, family: str, size: int, timeout: float = 90.0) -> dict[str, Any]:
    """Parent: run the child process (own Tk window), parse its JSON line."""
    proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--child", "--out", out_dir, "--family", family, "--size", str(size)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    out = (proc.stdout or "").strip()
    try:
        i = out.rfind("{"); data = json.loads(out[i:]) if i >= 0 else {}
    except Exception:
        data = {}
    if not data:
        data = {"error": f"child rc={proc.returncode}: {(proc.stderr or '')[-300:]}"}
    return data


# =========================================================================== Tk atlas builder (renders the alphabet with Tk)
def build_tk_atlas(out_dir: str, family: str, size: int, *, charset: str | None = None) -> tuple[Any, dict[str, Any]]:
    """Render the alphabet with the Tk font in own temp windows (one window per glyph) and capture each
    with PrintWindow; segment the glyph from the first ink column-run.  Returns (TkAtlas, meta)."""
    from PIL import Image
    charset = charset if charset is not None else ALPHABET
    # one window per glyph would be slow; render a grid of glyphs in a single window, each cell captured
    # by its own bbox: rely on Tk geometry (cell x positions) -> use per-glyph labels placed side by side.
    import tkinter as tk
    font_spec = _tk_font_spec(family, size)
    glyphs: dict[str, list[str]] = {}
    missing: list[str] = []
    # per-glyph capture: start one Tk child for ALL glyphs in a row layout, then crop by knowing the label bboxes
    # simpler and deterministic: launch a child process that renders the whole alphabet as one line, capture, segment.
    proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--alpha", "--out", out_dir, "--family", family, "--size", str(size)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    try:
        lines = [l for l in (proc.stdout or "").splitlines() if l.strip()]
        info = json.loads(lines[-1]) if lines else {}
    except Exception:
        info = {}
    if not info or not info.get("png"):
        return TkAtlas(), {"error": (proc.stderr or "")[-300:], "family": family, "size": size}
    img = Image.open(info["png"]).convert("L")
    px = img.load()
    W, H = img.size
    # cells: each glyph placed at x = 10 + i*cell_w (cell_w = info["cell_w"]); crop cell, find ink bbox, normalize
    cell_w, cell_h = info["cell_w"], info["cell_h"]
    for i, ch in enumerate(charset):
        x0 = 10 + i * cell_w
        rows = [[px[x, y] for x in range(x0, min(W, x0 + cell_w))] for y in range(0, min(H, cell_h + 10))]
        bmp = normalize_glyph(to_bitmap(rows, 160))
        if bmp:
            glyphs[ch] = bmp
        else:
            missing.append(ch)
    # map glyph_key -> first char in charset order
    atlas = TkAtlas()
    # ensure deterministic collision handling: add in charset order, first wins lookup
    for ch in charset:
        if ch in glyphs:
            atlas.add(ch, glyphs[ch])
    return atlas, {"family": family, "size": size, "glyphs": len(atlas), "missing": "".join(missing), "png": info["png"]}


def run_alpha(out_dir: str, family: str, size: int) -> dict[str, Any]:
    """Child: one own Tk window with every alphabet glyph in a horizontal row, capture its client PNG."""
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    import tkinter as tk
    from PIL import Image
    font_spec = _tk_font_spec(family, size)
    cell_w, cell_h = 26, 30
    n = len(ALPHABET)
    w = 10 * 2 + n * cell_w
    root = tk.Tk()
    try:
        root.title("AV glyph Tk alphabet")
        root.geometry(f"{w}x{cell_h + 20}+40+40")
        root.resizable(False, False)
        root.configure(bg=BG)
        for i, ch in enumerate(ALPHABET):
            lb = tk.Label(root, text=ch, bg=BG, fg=FG, font=font_spec)
            lb.place(x=8 + i * cell_w, y=6)
        root.update_idletasks(); root.deiconify()
        for _ in range(6):
            root.update_idletasks(); root.update(); time.sleep(0.02)
        root.update()
        img = _capture(int(root.winfo_id()), root.winfo_width(), root.winfo_height(), Image)
        png = out / f"tk_alpha_{family.replace(' ', '_')}_{size}.png"
        img.save(png)
        info = {"png": str(png), "cell_w": cell_w, "cell_h": cell_h, "x0": 8, "n": n, "width": img.size[0], "height": img.size[1]}
        print(json.dumps(info))
        return info
    finally:
        try: root.destroy()
        except Exception: pass


# =========================================================================== Tesseract baseline
def find_tesseract() -> str | None:
    try:
        from tools import av_ocr_env as env  # noqa: E402
        cands = [Path(os.environ.get("TEMP", "")) / "dsh-t592-ocr" / "portable" / "tesseract.exe"]
    except Exception:
        cands = []
    import glob
    for pat in (os.path.join(os.environ.get("TEMP", ""), "av-ocr-env-*", "tesseract*", "tesseract.exe"),
                os.path.join(os.environ.get("TEMP", ""), "dsh-t592-ocr", "portable", "tesseract.exe")):
        cands += [Path(p) for p in glob.glob(pat)]
    for c in cands:
        if c.is_file() and (c.parent / "tessdata" / "eng.traineddata").is_file():
            return str(c)
    import shutil
    return shutil.which("tesseract")


def run_tesseract(png: str, tess: str | None = None) -> dict[str, Any]:
    tess = tess or find_tesseract()
    if not tess:
        return {"available": False, "text": "", "error": "OCR_UNAVAILABLE"}
    env = dict(os.environ, TESSDATA_PREFIX=str(Path(tess).parent / "tessdata"))
    try:
        proc = subprocess.run([tess, png, "stdout", "-l", "eng", "--oem", "3", "--psm", "6"], capture_output=True, timeout=60, env=env, stdin=subprocess.DEVNULL)
        return {"available": True, "tesseract": tess, "returned": proc.returncode, "text": proc.stdout.decode("utf-8", "replace"), "stderr": proc.stderr.decode("utf-8", "replace")[:200]}
    except Exception as exc:
        return {"available": False, "text": "", "error": f"{type(exc).__name__}: {exc}"}


def crop_rows(png: str, box: list[int], shrink: int = 2) -> list[list[int]]:
    from PIL import Image
    img = Image.open(png).convert("L")
    x, y, w, h = container(box, shrink)
    c = img.crop((x, y, x + w, y + h))
    px = c.load()
    return [[px[i, j] for i in range(c.size[0])] for j in range(c.size[1])]


def analyse_png(info: dict[str, Any], tk_atlas: TkAtlas, pil: dict[str, Any], tess: str | None) -> dict[str, Any]:
    """Given a captured Tk PNG + widget bboxes, measure PIL-atlas decode, Tk-atlas decode, Tesseract, R&V."""
    out: dict[str, Any] = {"family": info["family"], "size": info["size"], "actual_font": info.get("tk_actual"), "png": info["png"], "rows": {}}
    for name, ref, box in (("label", LABEL, info["label_bbox"]), ("button", BUTTON, info["button_bbox"])):
        rows = crop_rows(info["png"], box)
        # PIL (T-618) atlas decode
        p = decode_rows_with_pil(rows, pil) if pil else {"text": "", "hits": 0, "exact": 0, "near": 0, "misses": 0}
        p_score = score_line(ref, p["text"])
        # Tk atlas decode
        bmp = to_bitmap(rows, 160)
        t = decode_bitmap_line(bmp, tk_atlas, space_gap=4)
        t_score = score_line(ref, t["text"])
        # render-and-verify: re-render decoded hypothesis in Tk (same font) and compare with source crop bitmaps
        out["rows"][name] = {"reference": ref, "pil_atlas": {**p, "score": p_score}, "tk_atlas": {**{k: t[k] for k in ("text", "hits", "exact", "near", "misses", "segments")}, "score": t_score}}
    # Tesseract on the whole PNG
    ocr = run_tesseract(info["png"], tess) if tess else {"available": False, "text": "", "error": "OCR_UNAVAILABLE"}
    txt = ocr.get("text", "") or ""
    out["tesseract"] = {"available": ocr.get("available", False), "text": txt.strip(), "label_cer": cer(LABEL, txt), "button_hit": (BUTTON.lower() in txt.lower()),
                        "label_hit": ("invoice 2026" in txt.lower()), "error": ocr.get("error")}
    return out


def render_and_verify_tk(out_dir: str, family: str, size: int, hypothesis: dict[str, str]) -> dict[str, Any]:
    """Re-render the decoded hypothesis (label + button texts) in a Tk window with the same font, capture
    via PrintWindow, and compare per-widget binary bitmaps with the source capture (bit accuracy)."""
    # implemented in parent: render hypothesis in Tk child, compare crops
    from PIL import Image
    out = Path(out_dir)
    proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--hyp", "--out", str(out), "--family", family, "--size", str(size),
                           "--label", hypothesis.get("label", ""), "--button", hypothesis.get("button", "")],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    try:
        lines = [l for l in (proc.stdout or "").splitlines() if l.strip()]
        info = json.loads(lines[-1]) if lines else {}
    except Exception:
        info = {}
    if not info.get("png"):
        return {"error": (proc.stderr or "")[-300:]}
    return info


def run_hyp(out_dir: str, family: str, size: int, label: str, button: str) -> dict[str, Any]:
    """Child: render arbitrary hypothesis texts with the same Tk font, capture.  Bboxes recorded."""
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    import tkinter as tk
    from PIL import Image
    font_spec = _tk_font_spec(family, size)
    root = tk.Tk()
    try:
        root.title(TITLE); root.geometry(f"{WIDTH}x{HEIGHT}+40+40"); root.resizable(False, False); root.configure(bg=BG)
        lbl = tk.Label(root, text=label, bg=BG, fg=FG, font=font_spec); lbl.place(x=20, y=18)
        btn = tk.Label(root, text=button, bg=BG, fg=FG, font=font_spec); btn.place(x=20, y=70)
        root.update_idletasks(); root.deiconify()
        for _ in range(6):
            root.update_idletasks(); root.update(); time.sleep(0.02)
        root.update()
        img = _capture(int(root.winfo_id()), root.winfo_width(), root.winfo_height(), Image)
        png = out / f"tk_hyp_{family.replace(' ', '_')}_{size}.png"; img.save(png)
        info = {"png": str(png), "label_bbox": [lbl.winfo_x(), lbl.winfo_y(), lbl.winfo_width(), lbl.winfo_height()],
                "button_bbox": [btn.winfo_x(), btn.winfo_y(), btn.winfo_width(), btn.winfo_height()]}
        print(json.dumps(info)); return info
    finally:
        try: root.destroy()
        except Exception: pass


def bit_compare(png_a: str, box_a: list[int], png_b: str, box_b: list[int]) -> dict[str, Any]:
    """Compare two widget crops pixel-by-pixel (bit accuracy on a common canvas up to the common size)."""
    ra = to_bitmap(crop_rows(png_a, box_a, 0), 160)
    rb = to_bitmap(crop_rows(png_b, box_b, 0), 160)
    wa, ha = len(ra[0]) if ra else 0, len(ra)
    wb, hb = len(rb[0]) if rb else 0, len(rb)
    if (ha, wa) != (hb, wb):
        return {"exact": False, "bit_accuracy": 0.0, "shape_ref": [ha, wa], "shape_hyp": [hb, wb]}
    total = ha * wa
    same = sum(1 for y in range(ha) for x in range(wa) if ra[y][x] == rb[y][x])
    return {"exact": same == total, "bit_accuracy": round(same / max(1, total), 4), "shape_ref": [ha, wa], "shape_hyp": [hb, wb]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="T-625 EXP-GLYPH-TK: glyph atlas on real Tk pixels")
    ap.add_argument("--out", required=True)
    ap.add_argument("--families", default="Segoe UI")
    ap.add_argument("--sizes", nargs="*", type=int, default=[10, 11, 12])
    ap.add_argument("--child", action="store_true"); ap.add_argument("--alpha", action="store_true"); ap.add_argument("--hyp", action="store_true")
    ap.add_argument("--family", default="Segoe UI"); ap.add_argument("--size", type=int, default=10)
    ap.add_argument("--label", default=""); ap.add_argument("--button", default="")
    a = ap.parse_args(argv)
    if a.child:
        run_child(a.out, a.family, a.size); return 0
    if a.alpha:
        run_alpha(a.out, a.family, a.size); return 0
    if a.hyp:
        run_hyp(a.out, a.family, a.size, a.label, a.button); return 0
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    families = [f.strip() for f in a.families.split(",") if f.strip()]
    pil = pil_atlas_decoders()
    tess = find_tesseract()
    report: dict[str, Any] = {"schema": SCHEMA, "title": TITLE, "label": LABEL, "button": BUTTON, "tk_version": None,
                              "pil_atlas": {"font": pil.get("meta", {}).get("font_name") if pil else None, "size_px": pil.get("meta", {}).get("size_px") if pil else None},
                              "tesseract": tess, "combos": []}
    for fam in families:
        for size in a.sizes:
            info = capture_tk_png(str(out), fam, size)
            if info.get("error"):
                report["combos"].append({"family": fam, "size": size, "error": info["error"]}); continue
            report["tk_version"] = info.get("tk_version")
            atlas, ameta = build_tk_atlas(str(out), fam, size)
            res = analyse_png(info, atlas, pil, tess)
            res["tk_atlas"] = {"glyphs": ameta.get("glyphs"), "missing": ameta.get("missing"), "png": ameta.get("png")}
            # render-and-verify with the Tk-atlas decoded hypothesis
            hyp = {n: res["rows"][n]["tk_atlas"]["text"] for n in ("label", "button")}
            hv = render_and_verify_tk(str(out), fam, size, hyp)
            if hv.get("png"):
                rv = {}
                for n in ("label", "button"):
                    rv[n] = bit_compare(info["png"], info[f"{n}_bbox"], hv["png"], hv[f"{n}_bbox"])
                res["render_and_verify_tk"] = rv
            report["combos"].append(res)
    (out / "glyph-tk-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    summary = [{"family": c.get("family"), "size": c.get("size"),
                "label_pil_hit": c.get("rows", {}).get("label", {}).get("pil_atlas", {}).get("score", {}).get("hit_rate"),
                "button_pil_hit": c.get("rows", {}).get("button", {}).get("pil_atlas", {}).get("score", {}).get("hit_rate"),
                "label_tk_hit": c.get("rows", {}).get("label", {}).get("tk_atlas", {}).get("score", {}).get("hit_rate"),
                "button_tk_hit": c.get("rows", {}).get("button", {}).get("tk_atlas", {}).get("score", {}).get("hit_rate"),
                "tk_label_text": c.get("rows", {}).get("label", {}).get("tk_atlas", {}).get("text"),
                "tk_button_text": c.get("rows", {}).get("button", {}).get("tk_atlas", {}).get("text"),
                "tess_label_hit": c.get("tesseract", {}).get("label_hit"), "tess_button_hit": c.get("tesseract", {}).get("button_hit"),
                "rv": {n: (c.get("render_and_verify_tk", {}).get(n) or {}).get("exact") for n in ("label", "button")}} for c in report["combos"]]
    print(json.dumps({"schema": SCHEMA, "combos": summary}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
