#!/usr/bin/env python
"""Capture only the repository's two named computer-control fixture windows.

No generic desktop capture is allowed: the target title must exactly match an
explicit fixture allowlist. This tool sends no input and does not change focus.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import computer_control as cc

FIXTURE_TITLES = frozenset({
    "Herness Computer Control Fixture",
    "Herness Computer Control WinForms Fixture",
})
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def is_allowed_fixture_title(title: str) -> bool:
    return title in FIXTURE_TITLES


def select_fixture_window(windows: list[dict[str, Any]], *, title: str, hwnd: int | None = None) -> dict[str, Any]:
    if not is_allowed_fixture_title(title):
        raise ValueError("FIXTURE_TITLE_NOT_ALLOWED")
    matches = [
        window for window in windows
        if window.get("title") == title and (hwnd is None or int(window.get("hwnd", -1)) == hwnd)
    ]
    if len(matches) != 1:
        raise LookupError("FIXTURE_WINDOW_NOT_UNIQUE" if matches else "FIXTURE_WINDOW_NOT_FOUND")
    return matches[0]


def capture_fixture(*, title: str, output: Path, hwnd: int | None = None) -> dict[str, Any]:
    if not is_allowed_fixture_title(title):
        raise ValueError("FIXTURE_TITLE_NOT_ALLOWED")
    window = select_fixture_window(cc.list_windows(visible_only=True), title=title, hwnd=hwnd)
    png = cc.screenshot_png(int(window["hwnd"]))
    if not png:
        raise RuntimeError("SCREENSHOT_FAILED_OR_PILLOW_UNAVAILABLE")
    if not png.startswith(PNG_SIGNATURE):
        raise RuntimeError("SCREENSHOT_NOT_PNG")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(png)
    return {
        "status": "CAPTURED",
        "title": title,
        "hwnd": int(window["hwnd"]),
        "path": str(output),
        "bytes": len(png),
        "input_actions": False,
        "focus_changed": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--title", required=True, choices=sorted(FIXTURE_TITLES))
    parser.add_argument("--hwnd", type=int)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = capture_fixture(title=args.title, output=args.out, hwnd=args.hwnd)
    except Exception as exc:
        result = {"status": "FAILED", "error": str(exc), "error_type": type(exc).__name__}
        print(json.dumps(result, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
