"""Windows preflight probe for computer control (read-only).

Extends av_uia_probe with monitor geometry, input desktop, package availability.
Usage: python -B tools/computer_control_windows_probe.py --out runs/computer-control/windows-preflight.json
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import computer_control as cc


def _monitor_info() -> dict:
    try:
        import ctypes, ctypes.wintypes as wt
        u32 = ctypes.windll.user32
        monitors = []
        @ctypes.WINFUNCTYPE(wt.BOOL, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(wt.RECT), ctypes.c_void_p)
        def cb(hmon, hdc, lprect, lparam):
            r = lprect.contents
            monitors.append({"left": r.left, "top": r.top,
                            "width": r.right - r.left, "height": r.bottom - r.top})
            return True
        u32.EnumDisplayMonitors(None, None, cb, 0)
        return {"count": len(monitors), "monitors": monitors}
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}


def _input_desktop() -> bool:
    try:
        import ctypes
        u32 = ctypes.windll.user32
        h = u32.OpenInputDesktop(0, False, 0x0100)  # DESKTOP_CREATEWINDOW
        if h:
            u32.CloseDesktop(h)
            return True
        return False
    except Exception:
        return False


def _pkg_version(name: str) -> str | None:
    exe = shutil.which(name)
    if not exe:
        return None
    try:
        r = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=10)
        return (r.stdout or r.stderr).strip().splitlines()[0] if (r.stdout or r.stderr) else None
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    report = {
        "schema": "computer-control-windows-preflight.v1",
        "host": {
            "os": platform.platform(),
            "python": sys.version.split()[0],
            "arch": platform.machine(),
        },
        "monitors": _monitor_info(),
        "input_desktop_open": _input_desktop(),
        "uia": None,
        "tesseract": _pkg_version("tesseract"),
        "node": _pkg_version("node"),
        "npm": _pkg_version("npm"),
        "dotnet": _pkg_version("dotnet"),
        "pillow": None,
        "comtypes_available": False,
    }
    try:
        import PIL
        report["pillow"] = PIL.__version__
    except Exception:
        pass
    try:
        import comtypes
        report["comtypes_available"] = True
        report["comtypes_version"] = comtypes.__version__
    except Exception:
        report["comtypes_available"] = False

    # UIA probe
    try:
        from tools import av_uia_probe as probe_mod
    except Exception:
        probe_mod = None
    # Reuse the probe logic
    try:
        import subprocess as sp
        r = sp.run([sys.executable, "-B", str(ROOT / "tools" / "av_uia_probe.py"), "--timeout-ms", "3000"],
                   capture_output=True, text=True, timeout=30, cwd=str(ROOT))
        if r.returncode == 0:
            report["uia"] = __import__("json").loads(r.stdout)
    except Exception as exc:
        report["uia"] = {"error": f"{type(exc).__name__}: {exc}"}

    # window count without titles
    try:
        wins = cc.list_windows(visible_only=False)
        report["windows_total"] = len(wins)
        report["windows_without_title"] = sum(1 for w in wins if not w.get("title"))
    except Exception as exc:
        report["windows_error"] = f"{type(exc).__name__}: {exc}"

    txt = __import__("json").dumps(report, ensure_ascii=False, indent=2)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())