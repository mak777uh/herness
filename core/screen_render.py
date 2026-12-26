"""Full-screen renderer for models without vision.

Renders the entire desktop as text: ASCII/Unicode block art (high-res) +
OCR text with coordinates + element tree + mouse position.  Everything is
text, so any LLM can "see" the screen through the command line.
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

# Block characters for rendering (dark to light)
BLOCKS = " .:-=+*#%@"
BLOCKS_HIGH = " \u2591\u2592\u2593\u2588"  # light shade to full block
# Unicode half-blocks for 2x vertical resolution
HALF_UPPER = "\u2580"  # upper half block
HALF_LOWER = "\u2584"  # lower half block
FULL_BLOCK = "\u2588"
EMPTY = " "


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
        sw = u32.GetSystemMetrics(0)  # SM_CXSCREEN
        sh = u32.GetSystemMetrics(1)  # SM_CYSCREEN
        hdc = u32.GetDC(0)
        memdc = gdi32.CreateCompatibleDC(hdc)
        bmp = gdi32.CreateCompatibleBitmap(hdc, sw, sh)
        gdi32.SelectObject(memdc, bmp)
        gdi32.BitBlt(memdc, 0, 0, sw, sh, hdc, 0, 0, 0x00CC0020)  # SRCCOPY
        # read pixels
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
    """Get current mouse cursor position."""
    try:
        import ctypes, ctypes.wintypes as wt
        p = (ctypes.c_long * 2)()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(p))
        return int(p[0]), int(p[1])
    except Exception:
        return 0, 0


def render_ascii(png_bytes: bytes, cols: int = 160, rows: int = 48) -> str:
    """Render a PNG as high-res Unicode block art.

    Uses half-block characters for 2x vertical resolution.
    Each character cell covers (img_w/cols) x (img_h/rows) pixels.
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
    # 2x vertical: each text row covers 2 pixel rows
    cell_w = max(1, iw // cols)
    cell_h = max(2, ih // rows // 2 * 2)  # even number for half-blocks
    actual_rows = ih // cell_h
    lines = []
    for ry in range(actual_rows):
        line = ""
        for rx in range(cols):
            # upper half
            y0 = ry * cell_h
            y1 = y0 + cell_h // 2
            x0 = rx * cell_w
            x1 = x0 + cell_w
            # sample upper and lower halves
            upper_pixels = []
            lower_pixels = []
            for py in range(y0, min(y1, ih)):
                for px in range(x0, min(x1, iw)):
                    upper_pixels.append(img.getpixel((px, py)))
            for py in range(y1, min(y0 + cell_h, ih)):
                for px in range(x0, min(x1, iw)):
                    lower_pixels.append(img.getpixel((px, py)))
            u_avg = sum(upper_pixels) // len(upper_pixels) if upper_pixels else 128
            l_avg = sum(lower_pixels) // len(lower_pixels) if lower_pixels else 128
            u_idx = u_avg // 32  # 0-7
            l_idx = l_avg // 32
            # Use half-blocks: if both halves same brightness, use full block or space
            if u_idx >= 6 and l_idx >= 6:
                line += " "
            elif u_idx >= 6 and l_idx < 6:
                line += "\u2584"  # lower half
            elif u_idx < 6 and l_idx >= 6:
                line += "\u2580"  # upper half
            else:
                # both dark: use full block with shade based on darker
                darker = min(u_idx, l_idx)
                if darker < 2:
                    line += "\u2588"  # full block
                elif darker < 4:
                    line += "\u2593"  # dark shade
                else:
                    line += "\u2592"  # medium shade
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
            # Use TSV output for bounding boxes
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
    """Context manager: write png_bytes to temp file, yield path, cleanup."""
    import tempfile, os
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


def render_screen(cols: int = 160, rows: int = 48, include_ocr: bool = True,
                  include_ascii: bool = True) -> dict[str, Any]:
    """Render the full desktop as text. Returns structured data + text block.

    Result keys:
      - ascii: Unicode block art string (if include_ascii)
      - ocr: list of {text, rect, conf} (if include_ocr)
      - mouse: [x, y]
      - screen: [w, h]
      - windows: list of {hwnd, title, rect}
      - text_block: combined text representation for the model
    """
    png = screenshot_full_screen()
    if not png:
        return {"error": "SCREENSHOT_FAILED", "message": "could not capture screen"}

    import ctypes
    u32 = ctypes.windll.user32
    sw, sh = u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)
    mx, my = get_mouse_pos()

    # Get window list
    try:
        from core import computer_control as cc
        wins = cc.list_windows(visible_only=True)
        win_list = [{"hwnd": w["hwnd"], "title": w["title"], "rect": w["rect"]} for w in wins if w["rect"][2] > 0 and w["rect"][3] > 0]
    except Exception:
        win_list = []

    ocr_results = ocr_screen(png) if include_ocr else []
    ascii_art = render_ascii(png, cols=cols, rows=rows) if include_ascii else ""

    # Build text block for the model
    text_lines = []
    text_lines.append(f"=== SCREEN {sw}x{sh} | mouse=({mx},{my}) | windows={len(win_list)} ===")
    text_lines.append("")

    if include_ascii and ascii_art:
        text_lines.append("--- LAYOUT (ASCII) ---")
        text_lines.append(ascii_art)
        text_lines.append("")

    if ocr_results:
        text_lines.append("--- TEXT ON SCREEN (OCR) ---")
        # Group by approximate row
        ocr_results.sort(key=lambda r: (r["rect"][1], r["rect"][0]))
        for r in ocr_results:
            x, y, w, h = r["rect"]
            text_lines.append(f"  [{x},{y}] ({w}x{h}) conf={r['conf']}: {r['text']}")
        text_lines.append("")

    text_lines.append("--- WINDOWS ---")
    for w in win_list[:20]:
        text_lines.append(f"  hwnd={w['hwnd']} {w['title'][:50]} rect={w['rect']}")
    text_lines.append("")
    text_lines.append(f"=== END SCREEN ===")

    text_block = "\n".join(text_lines)

    return {
        "screen": [sw, sh],
        "mouse": [mx, my],
        "windows": win_list,
        "ocr": ocr_results,
        "ascii": ascii_art,
        "text_block": text_block,
        "ocr_count": len(ocr_results),
    }