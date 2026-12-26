"""T-561 AV-UIA probe — reproducible availability/traversal report.

Read-only probe of the Windows UI Automation COM class (CUIAutomation) and,
if available, a single CacheRequest+FindAll capture on a temp window.  Never
registers or mutates system components; never fabricates a tree.

Usage:
    python -B tools/av_uia_probe.py [--hwnd N] [--timeout-ms 5000] [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import agent_view_win as w
from core import computer_control as cc


def _tesseract_available() -> dict:
    import shutil
    exe = shutil.which("tesseract")
    if not exe:
        return {"available": False}
    try:
        import subprocess
        out = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=10)
        return {"available": True, "path": exe, "version": (out.stdout or out.stderr).splitlines()[0] if (out.stdout or out.stderr) else ""}
    except Exception as exc:
        return {"available": False, "error": f"{type(exc).__name__}: {exc}"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hwnd", type=int, default=0)
    ap.add_argument("--timeout-ms", type=int, default=5000)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    report = {
        "schema": "agentview.uia-probe.v1",
        "host": {
            "os": platform.platform(),
            "python": sys.version.split()[0],
            "arch": platform.machine(),
            "processor": platform.processor(),
        },
        "uia": w.probe_uia(),
        "tesseract": _tesseract_available(),
        "pillow": None,
        "capture": None,
    }
    try:
        import PIL
        report["pillow"] = PIL.__version__
    except Exception:
        report["pillow"] = None

    hwnd = int(a.hwnd)
    if hwnd == 0:
        # try foreground
        try:
            hwnd = int(__import__("ctypes").windll.user32.GetForegroundWindow())
        except Exception:
            hwnd = 0
    report["target_hwnd"] = hwnd

    if report["uia"].get("available"):
        t0 = time.perf_counter()
        try:
            res = w.capture_uia(hwnd=hwnd, timeout_ms=int(a.timeout_ms))
            dt = round((time.perf_counter() - t0) * 1000, 3)
            if res.get("ok"):
                report["capture"] = {
                    "ok": True, "elapsed_ms": dt,
                    "raw_nodes": len(res.get("raw_nodes") or []),
                    "frame": res.get("frame"),
                }
            else:
                report["capture"] = {"ok": False, "elapsed_ms": dt, **{k: v for k, v in res.items() if k != "ok"}}
        except Exception as exc:
            report["capture"] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
    else:
        report["capture"] = {"ok": False, "skipped": "UIA_UNAVAILABLE", "detail": report["uia"]}

    txt = json.dumps(report, ensure_ascii=False, indent=2)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())