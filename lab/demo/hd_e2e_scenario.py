#!/usr/bin/env python
"""E2E-сценарий на hidden desktop через av_desktop API (R2-19).

Задача «агентская»: создать пользователя в Acme Portal (webapp.html),
используя смешанный контур:
  1. status/windows — восприятие (окно Chrome живо)
  2. cdp_fill uname/email — действие
  3. cdp_click #create — действие
  4. cdp_verify DOM innerText — независимая проверка (не self-report)
  5. shot — визуальное свидетельство

Это НЕ bench: один сценарий, честный verdict PASS/FAIL по DOM-read.
Запуск: python -B hd_e2e_scenario.py [--user NAME]
"""
import argparse
import json
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.av_desktop import HiddenDesktop  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default=None)
    a = ap.parse_args()
    user = a.user or f"e2e{uuid.uuid4().hex[:6]}"
    email = f"{user}@acme.io"

    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    steps = []

    def rec(name, r, ok=None):
        ok = bool(r.get("ok")) if ok is None else ok
        steps.append({"step": name, "ok": r.get("ok"),
                      "verdict": r.get("verdict"),
                      "ms": r.get("ms"), "rtt_ms": r.get("rtt_ms"),
                      "err": r.get("error")})
        print(json.dumps(steps[-1], ensure_ascii=False))
        return ok and r.get("ok", False)

    t0 = time.perf_counter()

    # 1. восприятие: статус + окна
    rec("status", hd.status())
    w = hd.windows()
    rec("windows", w)
    wins = (w.get("data") or {}).get("windows", [])
    chrome = [x for x in wins
              if "chrome" in str(x.get("name", "")).lower()]
    rec("chrome_window_present", {"ok": bool(chrome)}, bool(chrome))

    # 2. действия CDP
    rec("fill_uname", hd.cdp_fill("#uname", user, match="webapp"))
    rec("fill_email", hd.cdp_fill("#email", email, match="webapp"))
    rec("click_create", hd.cdp_click("#create", match="webapp"))
    time.sleep(0.3)

    # 3. независимая проверка: DOM-read, не self-report
    v = hd.cdp_verify(
        "document.getElementById('users').innerText", match="webapp")
    rec("verify_dom", v)
    table = str((v.get("data") or {}).get("value", ""))
    dom_ok = user in table and email in table

    # 4. визуальное свидетельство
    shot_path = Path(__file__).with_name("e2e_webapp_final.png")
    # match по title окна нестабилен (title = title страницы); "Chrome"
    # в имени окна стабилен, hwnd — самый точный, но эфемерен.
    rec("shot", hd.shot(shot_path, match="Chrome"))

    total_ms = (time.perf_counter() - t0) * 1000
    out = {
        "schema": "hd-e2e-scenario.v1",
        "task": "create user in Acme Portal via mixed executor contour",
        "user": user, "email": email,
        "steps": steps,
        "dom_confirmed": dom_ok,
        "table_excerpt": table[-300:],
        "total_ms": round(total_ms, 1),
        "shot": str(shot_path),
        "verdict": "PASS" if dom_ok else "FAIL",
    }
    dest = Path(__file__).with_name("hd_e2e_scenario_result.json")
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps({"verdict": out["verdict"], "total_ms": out["total_ms"],
                      "result": str(dest)}))
    return 0 if dom_ok else 1


if __name__ == "__main__":
    sys.exit(main())
