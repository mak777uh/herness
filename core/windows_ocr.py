"""OCR backend (best-effort): Tesseract TSV with image-relative text bounds.

When Tesseract is unavailable, or OCR cannot complete, the backend returns an
empty list (honest partial/unavailable result). Rectangles are relative to the
PNG passed to :func:`ocr_png`; callers must translate them to screen coordinates
using the screenshot's client-area origin and DPI transform.
"""
from __future__ import annotations

import csv
import io
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any


def _tesseract_exe() -> str | None:
    exe = shutil.which("tesseract")
    if exe:
        return exe
    # Common install locations
    for candidate in [r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                      r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"]:
        if Path(candidate).is_file():
            return candidate
    return None


def _parse_tsv(tsv: str) -> list[dict[str, Any]]:
    """Convert Tesseract word-level TSV rows into line-level boxes.

    Keeping line-level records preserves the existing ``text``/``rect`` API,
    while unioning word rectangles gives downstream hit-testing useful geometry.
    """
    if not tsv.strip():
        return []

    grouped: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    try:
        reader = csv.DictReader(io.StringIO(tsv), delimiter="\t")
        required = {
            "level", "page_num", "block_num", "par_num", "line_num",
            "left", "top", "width", "height", "conf", "text",
        }
        if not required.issubset(set(reader.fieldnames or [])):
            return []

        for row in reader:
            if row.get("level") != "5":
                continue
            text = (row.get("text") or "").strip()
            if not text:
                continue
            try:
                x = int(row["left"])
                y = int(row["top"])
                width = int(row["width"])
                height = int(row["height"])
                confidence = float(row["conf"])
            except (KeyError, TypeError, ValueError):
                continue
            if width <= 0 or height <= 0:
                continue

            key = (row["page_num"], row["block_num"], row["par_num"], row["line_num"])
            item = grouped.get(key)
            if item is None:
                grouped[key] = {
                    "words": [text],
                    "left": x,
                    "top": y,
                    "right": x + width,
                    "bottom": y + height,
                    "confidences": [confidence] if confidence >= 0 else [],
                }
            else:
                item["words"].append(text)
                item["left"] = min(item["left"], x)
                item["top"] = min(item["top"], y)
                item["right"] = max(item["right"], x + width)
                item["bottom"] = max(item["bottom"], y + height)
                if confidence >= 0:
                    item["confidences"].append(confidence)
    except (csv.Error, UnicodeError, TypeError):
        return []

    output: list[dict[str, Any]] = []
    for item in grouped.values():
        record: dict[str, Any] = {
            "text": " ".join(item["words"]),
            "rect": [
                item["left"],
                item["top"],
                item["right"] - item["left"],
                item["bottom"] - item["top"],
            ],
        }
        confidences = item["confidences"]
        if confidences:
            record["confidence"] = round(sum(confidences) / len(confidences), 1)
        output.append(record)
    return output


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
                [exe, path, "stdout", "tsv", "--psm", "6", "-l", lang],
                capture_output=True,
                text=True,
                timeout=30,
            )
            if proc.returncode != 0:
                return []
            return _parse_tsv(proc.stdout or "")
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass
    except Exception:
        return []


def ocr_available() -> bool:
    return _tesseract_exe() is not None
