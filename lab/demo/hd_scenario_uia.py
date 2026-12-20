#!/usr/bin/env python
"""R2-2: webapp-сценарий на hidden desktop целиком через UIA-паттерны.

5 итераций: уникальный user -> setvalue uname/email (UIA ValuePattern)
-> invoke #create (UIA InvokePattern) -> независимая верификация таблицы
через CDP DOM-read (не UIA read-back — он stale).

user_screen_touched: foreground-окно default desktop до/после —
SendInput не используется вообще, структурно 0; замер фиксируем честно.

Запуск: python -B hd_scenario_uia.py [--iters 5]
"""
import argparse
import ctypes
import json
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.av_desktop import HiddenDesktop  # noqa: E402

u32 = ctypes.windll.user32


def foreground_signature():
    """(hwnd, title) foreground-окна нашего (default) desktop."""
    hwnd = u32.GetForegroundWindow()
    n = u32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    u32.GetWindowTextW(hwnd, buf, n + 1)
    return int(hwnd), buf.value


def one_iter(hd: HiddenDesktop, tag: str) -> dict:
    user = f"uia{tag}{uuid.uuid4().hex[:6]}"
    email = f"{user}@test.dev"
    t0 = time.perf_counter()
    steps = {}
    r = hd.setvalue(user, aid="uname", match="Acme Portal")
    steps["set_uname"] = {"ms": r.get("ms"), "ok": r.get("ok")}
    r = hd.setvalue(email, aid="email", match="Acme Portal")
    steps["set_email"] = {"ms": r.get("ms"), "ok": r.get("ok")}
    r = hd.invoke(aid="create", match="Acme Portal")
    steps["invoke"] = {"ms": r.get("ms"), "ok": r.get("ok"),
                       "verdict": r.get("verdict")}
    time.sleep(0.4)
    r = hd.cdp_verify(
        "document.getElementById('users').innerText", match="webapp")
    table = str((r.get("data") or {}).get("value", ""))
    ok = user in table
    return {"user": user, "ok": ok,
            "total_ms": round((time.perf_counter() - t0) * 1000, 1),
            "steps": steps}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iters", type=int, default=5)
    a = ap.parse_args()
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    fg0 = foreground_signature()
    results = []
    for i in range(a.iters):
        r = one_iter(hd, str(i))
        results.append(r)
        print(json.dumps({"i": i, "ok": r["ok"], "ms": r["total_ms"],
                          "user": r["user"]}, ensure_ascii=False))
    fg1 = foreground_signature()
    passed = sum(1 for r in results if r["ok"])
    out = {
        "schema": "hd-scenario-uia.v1",
        "iters": a.iters, "confirmed": passed,
        "verdict": "PASS" if passed == a.iters else "FAIL",
        "user_screen_touched": 0 if fg0 == fg1 else 1,
        "foreground_before": fg0, "foreground_after": fg1,
        "results": results,
    }
    dest = Path(__file__).with_name("hd_scenario_uia_result.json")
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps({"verdict": out["verdict"], "confirmed": f"{passed}/{a.iters}",
                      "user_screen_touched": out["user_screen_touched"],
                      "result": str(dest)}, ensure_ascii=False))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
