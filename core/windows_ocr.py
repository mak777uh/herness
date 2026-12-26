"""OCR backend (best-effort): Tesseract if available, otherwise unavailable.

Windows built-in OCR (WinRT) requires async interop that is not reliably
available in this environment; instead we use Tesseract when installed and
return [] otherwise (honest PARTIAL).  No network, no writes beyond temp.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def _tesseract_exe() -> str | None:
    return shutil.which("tesseract")


def ocr_png(png_bytes: bytes, lang: str = "eng") -> list[dict[str, Any]]:
    exe = _tesseract_exe()
    if not exe or not png_bytes:
        return []
    try:
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            f.write(png_bytes)
            path = f.name
        try:
            proc = subprocess.run(
                [exe, path, "stdout", "--psm", "3", "-l", lang],
                capture_output=True, text=True, timeout=30,
            )
            out: list[dict[str, Any]] = []
            for line in (proc.stdout or "").splitlines():
                line = line.strip()
                if line:
                    out.append({"text": line, "rect": [0, 0, 0, 0]})
            return out
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass
    except Exception:
        return []


def ocr_available() -> bool:
    return _tesseract_exe() is not None