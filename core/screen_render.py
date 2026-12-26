"""Full-screen renderer for models without vision.

Renders the entire desktop as text: high-res braille/ASCII art + OCR text
with coordinates + element tree + mouse position.  Everything is text, so any
LLM can "see" the screen through the command line.

Resolution: braille mode gives 2x4 dots per character (8 pixels/char),
allowing up to ~480x320 effective pixels at 240x80 chars.
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import io
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

# Braille patterns: 2x4 dot grid per character (U+2800 base)
# Dot positions: (col0,row0)=bit0, (col1,row0)=bit3, (col0,row1)=bit1, ...
BRAILLE_BASE = 0x2800
BRAILLE_MAP = [
    [0x01, 0x08],
    [0x02, 0x10],
    [0x04, 0x20],
    [0x40, 0x80],
]
# Simple block chars for fallback
BLOCKS = " .:-=+*#%@"
HALF_UPPER = "\u2580"
HALF_LOWER = "\u2584"
FULL_BLOCK = "\u2588"


def screenshot_full_screen() -> bytes | None:
    """Capture the entire desktop to PNG bytes via BitBlt."""
    try:
        from PIL import Image
    except Exception:
        return None
    if not sys.platform.startswith("win"):
        return None
    try:
        u32 = ctypes.windll.user32
        gdi32 = ctypes.windll.gdi32
        sw = u32.GetSystemMetrics(0)
        sh = u32.GetSystemMetrics(1)
        hdc = u32.GetDC(0)
        memdc = gdi32.CreateCompatibleDC(hdc)
        bmp = gdi32.CreateCompatibleBitmap(hdc, sw, sh)
        gdi32.SelectObject(memdc, bmp)
        gdi32.BitBlt(memdc, 0, 0, sw, sh, hdc, 0, 0, 0x00CC0020)
        import struct
        bmi = ctypes.create_string_buffer(40)
        struct.pack_into("<IiiHHIIiiII", bmi, 0, 40, sw, -sh, 1, 32, 0, 0, 0, 0, 0, 0)
        buf = ctypes.create_string_buffer(sw * sh * 4)
        gdi32.GetDIBits(memdc, bmp, 0, sh, buf, bmi, 0)
        img = Image.frombuffer("RGBA", (sw, sh), buf.raw, "raw", "BGRA", 0, 1)
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(memdc)
        u32.ReleaseDC(0, hdc)
        out = io.BytesIO()
        img.save(out, format="PNG")
        return out.getvalue()
    except Exception:
        return None


def get_mouse_pos() -> tuple[int, int]:
    try:
        p = (ctypes.c_long * 2)()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(p))
        return int(p[0]), int(p[1])
    except Exception:
        return 0, 0


def render_braille(png_bytes: bytes, cols: int = 240, rows: int = 60) -> str:
    """Render PNG as braille art (2x4 dots per char = 8 pixels/char).

    Effective resolution: cols*2 x rows*4 pixels.
    """
    try:
        from PIL import Image
    except Exception:
        return "[PIL unavailable]"
    try:
        img = Image.open(io.BytesIO(png_bytes)).convert("L")
    except Exception:
        return "[image load failed]"
    iw, ih = img.size
    # Each braille char covers 2x4 pixels
    cell_w = max(1, iw // (cols * 2)) * 2  # round to even
    cell_h = max(4, (ih // (rows * 4)) * 4)  # round to multiple of 4
    actual_cols = iw // 2  # max possible
    actual_rows = ih // 4
    cols = min(cols, actual_cols)
    rows = min(rows, actual_rows)
    lines = []
    for ry in range(rows):
        line = ""
        for rx in range(cols):
            px0 = rx * 2
            py0 = ry * 4
            code = 0
            for dy in range(4):
                for dx in range(2):
                    px = px0 + dx
                    py = py0 + dy
                    if px < iw and py < ih:
                        val = img.getpixel((px, py))
                        if val < 128:  # dark pixel → dot
                            code |= BRAILLE_MAP[dy][dx]
            line += chr(BRAILLE_BASE + code)
        lines.append(line.rstrip())
    return "\n".join(lines)


def render_halfblock(png_bytes: bytes, cols: int = 160, rows: int = 48) -> str:
    """Render PNG as half-block art (1x2 pixels per char)."""
    try:
        from PIL import Image
    except Exception:
        return "[PIL unavailable]"
    try:
        img = Image.open(io.BytesIO(png_bytes)).convert("L")
    except Exception:
        return "[image load failed]"
    iw, ih = img.size
    cell_w = max(1, iw // cols)
    cell_h = max(2, (ih // rows // 2) * 2)
    actual_rows = ih // cell_h
    lines = []
    for ry in range(actual_rows):
        line = ""
        for rx in range(cols):
            x0 = rx * cell_w
            y0 = ry * cell_h
            y1 = y0 + cell_h // 2
            upper = []
            lower = []
            for py in range(y0, min(y1, ih)):
                for px in range(x0, min(x0 + cell_w, iw)):
                    upper.append(img.getpixel((px, py)))
            for py in range(y1, min(y0 + cell_h, ih)):
                for px in range(x0, min(x0 + cell_w, iw)):
                    lower.append(img.getpixel((px, py)))
            u = sum(upper) // len(upper) if upper else 128
            l = sum(lower) // len(lower) if lower else 128
            u_dark = u < 128
            l_dark = l < 128
            if u_dark and l_dark:
                line += "\u2588"
            elif u_dark and not l_dark:
                line += "\u2580"
            elif not u_dark and l_dark:
                line += "\u2584"
            else:
                line += " "
        lines.append(line.rstrip())
    return "\n".join(lines)


def ocr_screen(png_bytes: bytes, lang: str = "eng") -> list[dict[str, Any]]:
    """Run Tesseract OCR on full screen, return list of {text, rect:[x,y,w,h], conf}."""
    tesseract = None
    import shutil
    tesseract = shutil.which("tesseract")
    if not tesseract:
        for c in [r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                  r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"]:
            if Path(c).is_file():
                tesseract = c
                break
    if not tesseract:
        return []
    try:
        with _temp_png(png_bytes) as path:
            proc = subprocess.run(
                [tesseract, path, "stdout", "--psm", "11", "-l", lang, "tsv"],
                capture_output=True, text=True, timeout=60)
            results = []
            for line in (proc.stdout or "").splitlines():
                parts = line.split("\t")
                if len(parts) >= 12 and parts[0] != "level":
                    try:
                        conf = float(parts[10])
                        if conf < 30:
                            continue
                        text = parts[11].strip()
                        if not text:
                            continue
                        x, y, w, h = int(parts[6]), int(parts[7]), int(parts[8]), int(parts[9])
                        if w <= 0 or h <= 0:
                            continue
                        results.append({"text": text, "rect": [x, y, w, h], "conf": round(conf, 1)})
                    except (ValueError, IndexError):
                        continue
            return results
    except Exception:
        return []


def _temp_png(png_bytes: bytes):
    class _Ctx:
        def __init__(self, data):
            self.data = data
            self.path = None
        def __enter__(self):
            fd, self.path = tempfile.mkstemp(suffix=".png")
            os.write(fd, self.data)
            os.close(fd)
            return self.path
        def __exit__(self, *args):
            try:
                os.unlink(self.path)
            except OSError:
                pass
    return _Ctx(png_bytes)


def render_screen(cols: int = 240, rows: int = 60, include_ocr: bool = True,
                  include_ascii: bool = True, mode: str = "braille") -> dict[str, Any]:
    """Render the full desktop as text.

    mode: 'braille' (2x4 dots/char, highest res) or 'halfblock' (1x2 pixels/char)
    cols/rows: character grid dimensions (default 240x60 = 480x240 pixels in braille mode)
    """
    png = screenshot_full_screen()
    if not png:
        return {"error": "SCREENSHOT_FAILED", "message": "could not capture screen"}

    u32 = ctypes.windll.user32
    sw, sh = u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)
    mx, my = get_mouse_pos()

    try:
        from core import computer_control as cc
        wins = cc.list_windows(visible_only=True)
        win_list = [{"hwnd": w["hwnd"], "title": w["title"], "rect": w["rect"]} for w in wins if w["rect"][2] > 0 and w["rect"][3] > 0]
    except Exception:
        win_list = []

    ocr_results = ocr_screen(png) if include_ocr else []

    if mode == "braille":
        ascii_art = render_braille(png, cols=cols, rows=rows) if include_ascii else ""
        eff_w, eff_h = cols * 2, rows * 4
    else:
        ascii_art = render_halfblock(png, cols=cols, rows=rows) if include_ascii else ""
        eff_w, eff_h = cols, rows * 2

    # Build text block
    text_lines = []
    text_lines.append(f"=== SCREEN {sw}x{sh} | render={eff_w}x{eff_h} | mouse=({mx},{my}) | windows={len(win_list)} | ocr={len(ocr_results)} ===")
    text_lines.append("")

    if include_ascii and ascii_art:
        text_lines.append("--- LAYOUT (braille) ---")
        text_lines.append(ascii_art)
        text_lines.append("")

    if ocr_results:
        text_lines.append("--- TEXT ON SCREEN (OCR) ---")
        ocr_results.sort(key=lambda r: (r["rect"][1], r["rect"][0]))
        for r in ocr_results:
            x, y, w, h = r["rect"]
            text_lines.append(f"  [{x:4d},{y:4d}] ({w:3d}x{h:2d}) conf={r['conf']:5.1f}: {r['text']}")
        text_lines.append("")

    text_lines.append("--- WINDOWS ---")
    for w in win_list[:25]:
        text_lines.append(f"  hwnd={w['hwnd']} {w['title'][:50]} rect={w['rect']}")
    text_lines.append("")
    text_lines.append(f"=== END SCREEN ===")

    text_block = "\n".join(text_lines)

    return {
        "screen": [sw, sh],
        "render": [eff_w, eff_h],
        "mouse": [mx, my],
        "windows": win_list,
        "ocr": ocr_results,
        "ascii": ascii_art,
        "text_block": text_block,
        "ocr_count": len(ocr_results),
        "mode": mode,
    }