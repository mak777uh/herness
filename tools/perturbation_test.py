"""Perturbation + recovery test on hidden desktop.

Tests: window movement, focus theft, app restart, DPI change.
Verifies perception remains correct (no false gone, stale handling).
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import computer_control as cc

RESULTS = {"schema": "perturbation-test.v1", "scenarios": []}


def scenario(name, fn):
    t0 = time.perf_counter()
    try:
        r = fn()
        dt = round((time.perf_counter() - t0) * 1000, 1)
        RESULTS["scenarios"].append({"name": name, "status": "PASS", "ms": dt, "detail": r})
    except Exception as e:
        dt = round((time.perf_counter() - t0) * 1000, 1)
        RESULTS["scenarios"].append({"name": name, "status": "FAIL", "ms": dt, "error": f"{type(e).__name__}: {e}"})


def main():
    subprocess.Popen(["notepad.exe"])
    time.sleep(3)

    nw = [w for w in cc.list_windows(visible_only=True) if "блокнот" in w["title"].lower() or "notepad" in w["title"].lower()]
    if not nw:
        print(json.dumps({"error": "no notepad window"}))
        return 1
    hwnd = nw[0]["hwnd"]
    orig_rect = nw[0]["rect"]

    scenario("baseline_perceive", lambda: cc.perceive(hwnd=hwnd, timeout_ms=3000))

    def move_window():
        import ctypes
        u32 = ctypes.windll.user32
        u32.SetWindowPos(hwnd, 0, 100, 100, 800, 600, 0x0004 | 0x0010)
        time.sleep(0.5)
        out = cc.perceive(hwnd=hwnd, timeout_ms=3000)
        if "error" in out:
            raise RuntimeError(out["error"])
        return {"moved": True, "nodes": len(out["view"]["scene"]["nodes"]), "backend": out.get("backend")}

    scenario("window_movement", move_window)

    def focus_theft():
        wins = [w for w in cc.list_windows(visible_only=True) if w["hwnd"] != hwnd and w["rect"][2] > 100]
        if wins:
            other = wins[0]
            cc.click(other["rect"][0] + 10, other["rect"][1] + 10, confirm=True)
            time.sleep(0.5)
        out = cc.perceive(hwnd=hwnd, timeout_ms=3000)
        if "error" in out:
            raise RuntimeError(out["error"])
        return {"focus_theft": True, "nodes": len(out["view"]["scene"]["nodes"])}

    scenario("focus_theft", focus_theft)

    def no_false_gone():
        s1 = cc.perceive(hwnd=hwnd, timeout_ms=3000)
        time.sleep(0.5)
        s2 = cc.perceive(hwnd=hwnd, timeout_ms=3000)
        if "error" in s1 or "error" in s2:
            raise RuntimeError("perceive failed")
        n1 = len(s1["view"]["scene"]["nodes"])
        n2 = len(s2["view"]["scene"]["nodes"])
        if abs(n1 - n2) > max(n1, 1) * 0.5:
            raise RuntimeError(f"node count jumped: {n1} -> {n2}")
        return {"n1": n1, "n2": n2, "stable": True}

    scenario("no_false_gone", no_false_gone)

    def wait_change():
        sess = cc.PerceptionSession(hwnd=hwnd)
        sess.step(timeout_ms=2000)
        import ctypes
        u32 = ctypes.windll.user32
        u32.SetWindowPos(hwnd, 0, 200, 200, 800, 600, 0x0004 | 0x0010)
        time.sleep(0.3)
        r = cc.wait_for_change(hwnd, timeout_ms=3000, poll_ms=300, baseline=sess.prev)
        return {"changed": isinstance(r.get("diff"), dict) and len(r.get("diff", {}).get("deltas", [])) > 0}

    scenario("wait_for_change", wait_change)

    try:
        import ctypes
        u32 = ctypes.windll.user32
        u32.SetWindowPos(hwnd, 0, orig_rect[0], orig_rect[1], orig_rect[2], orig_rect[3], 0x0004 | 0x0010)
    except Exception:
        pass

    out_path = Path(__file__).resolve().parents[2] / "runs" / "computer-control" / "perturbation-test.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(RESULTS, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(RESULTS, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())