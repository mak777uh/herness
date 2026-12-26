"""comtypes-based UIA collector for computer_control.

Uses an isolated venv (.computer-control-bench/python-comtypes) that has
comtypes installed, because the bundled Python does not.  The worker runs in
a subprocess; the parent communicates via JSON over stdin/stdout with a
kill-timeout.

Falls back gracefully (UIA_UNAVAILABLE) if comtypes is not installed.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
VENV_PYTHON = REPO / ".computer-control-bench" / "python-comtypes" / "Scripts" / "python.exe"
WORKER = REPO / "tools" / "computer_control_uia_worker.py"

# Fallback: try bundled python (will fail if comtypes not installed there)
_BUNDLED_PYTHON = None
try:
    import sys as _s
    _BUNDLED_PYTHON = _s.executable
except Exception:
    pass


def _python_exe() -> str | None:
    if VENV_PYTHON.is_file():
        return str(VENV_PYTHON)
    # try bundled
    try:
        import comtypes  # noqa: F401
        return sys.executable
    except Exception:
        return None


def available() -> bool:
    py = _python_exe()
    if not py:
        return False
    try:
        r = subprocess.run([py, "-c", "import comtypes; print('ok')"],
                           capture_output=True, text=True, timeout=10)
        return "ok" in (r.stdout or "")
    except Exception:
        return False


def capture(hwnd: int = 0, timeout_ms: int = 5000) -> dict[str, Any]:
    py = _python_exe()
    if not py:
        return {"ok": False, "error": "UIA_UNAVAILABLE",
                "message": "comtypes Python not found (run venv setup)"}
    if not WORKER.is_file():
        return {"ok": False, "error": "UIA_UNAVAILABLE",
                "message": f"worker not found: {WORKER}"}
    try:
        proc = subprocess.Popen(
            [py, "-B", str(WORKER)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace")
    except OSError as exc:
        return {"ok": False, "error": "UIA_UNAVAILABLE", "message": str(exc)}
    try:
        out, err = proc.communicate(
            json.dumps({"hwnd": int(hwnd), "timeout_ms": int(timeout_ms)}),
            timeout=timeout_ms / 1000.0 + 2)
    except subprocess.TimeoutExpired:
        proc.kill()
        try:
            proc.communicate(timeout=5)
        except Exception:
            pass
        return {"ok": False, "error": "TIMEOUT_PROVIDER",
                "message": f"UIA capture exceeded {timeout_ms} ms"}
    lines = [ln for ln in (out or "").splitlines() if ln.strip()]
    if not lines:
        return {"ok": False, "error": "UIA_UNAVAILABLE",
                "message": "worker produced no output", "stderr": (err or "")[:500]}
    try:
        return json.loads(lines[-1])
    except json.JSONDecodeError as exc:
        return {"ok": False, "error": "UIA_UNAVAILABLE",
                "message": f"bad JSON: {exc}", "stderr": (err or "")[:500]}