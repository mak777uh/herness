"""Stage A read-only backend comparison on a WinForms fixture.

Launches tools/fixture_winforms.exe, captures via UIA (comtypes), Win32-fallback,
MSAA, and (if available) CDP.  Outputs backend-matrix.json with metrics.

Usage: python -B tools/stage_a_bench.py [--out PATH]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import computer_control as cc
from core import computer_control_uia as cuia
from core import msaa_perception as msaa

FIXTURE_EXE = ROOT / "tools" / "fixture_winforms.exe"


def _launch_fixture(wait_sec: float = 3.0) -> int | None:
    if not FIXTURE_EXE.is_file():
        return None
    subprocess.Popen([str(FIXTURE_EXE), "15"])
    time.sleep(wait_sec)
    wins = [w for w in cc.list_windows(visible_only=True)
            if "fixture" in w["title"].lower() or "AV-FIXTURE" in w["title"]]
    return wins[0]["hwnd"] if wins else None


def _measure_backend(name: str, fn) -> dict:
    t0 = time.perf_counter()
    try:
        result = fn()
        dt = round((time.perf_counter() - t0) * 1000, 3)
        if isinstance(result, dict) and "error" in result:
            return {"backend": name, "status": "ERROR", "error": result["error"],
                    "latency_ms": dt, "nodes": 0, "named": 0, "password_leaks": 0}
        nodes = result if isinstance(result, list) else result.get("raw_nodes", []) if isinstance(result, dict) else []
        named = sum(1 for n in nodes if (n.get("name") or "").strip())
        pw_leaks = sum(1 for n in nodes if n.get("value") and "password" in str(n.get("kind", "")).lower())
        return {"backend": name, "status": "OK", "latency_ms": dt,
                "nodes": len(nodes), "named": named, "password_leaks": pw_leaks,
                "expected_controls": 4, "found_controls": min(len(nodes), 4)}
    except Exception as exc:
        dt = round((time.perf_counter() - t0) * 1000, 3)
        return {"backend": name, "status": "EXCEPTION", "error": f"{type(exc).__name__}: {exc}",
                "latency_ms": dt, "nodes": 0, "named": 0, "password_leaks": 0}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="runs/computer-control/stage-a-matrix.json")
    a = ap.parse_args()

    hwnd = _launch_fixture()
    if hwnd is None:
        print("ERROR: fixture not found")
        return 1

    results = []

    # UIA (comtypes)
    def uia_fn():
        from core import computer_control_uia as cuia
        return cuia.capture(hwnd=hwnd, timeout_ms=5000).get("raw_nodes", [])
    results.append(_measure_backend("uia-comtypes", uia_fn))

    # Win32 fallback
    def win32_fn():
        from core import agent_view_win_fallback as fb
        snap = fb.read_win32(hwnd)
        return snap.get("children", [])
    results.append(_measure_backend("win32", win32_fn))

    # MSAA
    def msaa_fn():
        return msaa.read_msaa(hwnd)
    results.append(_measure_backend("msaa", msaa_fn))

    # CDP (probably not available for WinForms)
    def cdp_fn():
        if not cc.cdp_available():
            raise RuntimeError("CDP_UNAVAILABLE")
        return cc.cdp_nodes()
    results.append(_measure_backend("cdp", cdp_fn))

    # OCR (probably no tesseract)
    def ocr_fn():
        from core import windows_ocr as wo
        if not wo.ocr_available():
            raise RuntimeError("OCR_UNAVAILABLE")
        png = cc.screenshot_png(hwnd)
        return wo.ocr_png(png) if png else []
    results.append(_measure_backend("ocr", ocr_fn))

    matrix = {
        "schema": "stage-a-backend-matrix.v1",
        "fixture": "WinForms (Label, TextBox, Button, CheckBox)",
        "hwnd": hwnd,
        "results": results,
    }

    out_path = Path(a.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(matrix, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(matrix, ensure_ascii=False, indent=2))

    # cleanup
    try:
        import subprocess as sp
        sp.run(["taskkill", "/F", "/IM", "fixture_winforms.exe"], capture_output=True)
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())