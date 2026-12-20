#!/usr/bin/env python
"""R2-4 action-mix: CDP-сценарий fill+click+verify x N на hidden desktop.

Разведочный замер (порог для CDP-пути в R2-4 не объявлялся — фиксируем
как observation, не acceptance). Честные per-step ms + p50/p95.

Запуск: python -B hd_bench_cdp.py [--n 20]
"""
import argparse
import json
import statistics
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.av_desktop import HiddenDesktop  # noqa: E402


def pct(rows, q):
    rows = sorted(rows)
    return rows[min(len(rows) - 1, int(len(rows) * q))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20)
    a = ap.parse_args()
    hd = HiddenDesktop(auto_spawn=True, timeout=60)
    fills, clicks, verifies, totals = [], [], [], []
    ok_count = 0
    for i in range(a.n):
        user = f"bench{uuid.uuid4().hex[:6]}"
        t0 = time.perf_counter()
        r1 = hd.cdp_fill("#uname", user, match="webapp")
        r2 = hd.cdp_fill("#email", f"{user}@t.dev", match="webapp")
        t_fill = time.perf_counter()
        r3 = hd.cdp_click("#create", match="webapp")
        t_click = time.perf_counter()
        time.sleep(0.3)  # даём DOM-обработчику отработать; в verify не входит
        t_wait = time.perf_counter()
        r4 = hd.cdp_verify(
            "document.getElementById('users').innerText", match="webapp")
        t_ver = time.perf_counter()
        table = str((r4.get("data") or {}).get("value", ""))
        ok = user in table
        ok_count += ok
        fills.append((t_fill - t0) * 1000)
        clicks.append((t_click - t_fill) * 1000)
        verifies.append((t_ver - t_wait) * 1000)
        totals.append((t_ver - t0) * 1000)
        print(json.dumps({"i": i, "ok": ok,
                          "total_ms": round(totals[-1], 1)}))
    out = {
        "schema": "hd-bench-cdp.v1", "n": a.n, "confirmed": ok_count,
        "verdict": "PASS" if ok_count == a.n else "FAIL",
        "note": "прогон под prereg lab/prereg/HD-CDP-LATENCY-R1.json "
                "(порог: per-step p50<=120ms, total_p50<=700ms, confirmed==n)",
        "fill_p50": round(pct(fills, .5), 1), "fill_p95": round(pct(fills, .95), 1),
        "click_p50": round(pct(clicks, .5), 1), "click_p95": round(pct(clicks, .95), 1),
        "verify_p50": round(pct(verifies, .5), 1),
        "total_p50": round(pct(totals, .5), 1),
        "total_p95": round(pct(totals, .95), 1),
        "total_max": round(max(totals), 1),
    }
    dest = Path(__file__).with_name("hd_bench_cdp_result.json")
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
