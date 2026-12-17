#!/usr/bin/env python3
"""T-268 quantitative M1 latency breakdown from saved E2E result rows (no live calls)."""
from __future__ import annotations

import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LAB = Path(r"C:\111\herness-lab")
STAMPS = ["20261217-071244", "20261217-073233", "20261217-080039"]


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 1) if xs else None


def main():
    runs = []
    for stamp in STAMPS:
        path = LAB / "results" / "E2E-PERIODIC" / stamp / "result.json"
        d = json.loads(path.read_text(encoding="utf-8-sig"))
        rows = []
        for i, row in enumerate(d["rows"], 1):
            t = row.get("telemetry") or {}
            provider = t.get("provider_ms")
            total = t.get("total_ms")
            wall = t.get("wall_ms")
            warm_ask = t.get("warm_ask_ms")
            enqueue = t.get("enqueue_to_worker_ms")
            room = t.get("room_ms")
            http = row.get("http_seconds")
            rec = {
                "index": i,
                "question_id": row.get("question_id"),
                "verdict": row.get("verdict"),
                "strict_verdict": row.get("strict_verdict"),
                "seconds": row.get("seconds"),
                "http_seconds": http,
                "http_ms": round(http * 1000) if isinstance(http, (int, float)) else None,
                "total_ms": total,
                "wall_ms": wall,
                "enqueue_to_worker_ms": enqueue,
                "warm_boot_ms": t.get("warm_boot_ms"),
                "warm_ask_ms": warm_ask,
                "provider_ms": provider,
                "room_ms": room,
                "warm_boot_if_added_ms": (total + t.get("warm_boot_ms", 0)) if total is not None else None,
                "prepost_residual_ms": round(wall - warm_ask) if wall is not None and warm_ask is not None else None,
                "host_total_ms": round(total - provider) if total is not None and provider is not None else None,
                "host_share_pct": round(100.0 * (total - provider) / total, 1) if total and provider is not None else None,
                "provider_share_pct": round(100.0 * provider / total, 1) if total and provider is not None else None,
                "provider_bound_e0195": (provider >= 2500 or (total and provider / total >= 0.60)) if provider is not None and total else None,
                "http_minus_total_ms": round(http * 1000 - total) if isinstance(http, (int, float)) and total is not None else None,
                "total_minus_enqueue_wall_ms": round(total - (enqueue or 0) - (wall or 0)) if total is not None else None,
                "warm_ask_minus_provider_room_ms": round(warm_ask - (provider or 0) - (room or 0)) if warm_ask is not None else None,
                "first_feedback_ms": row.get("first_feedback_ms", t.get("first_feedback_ms")),
                "calls": row.get("calls", t.get("calls")),
                "reasoning_effort": t.get("reasoning_effort"),
                "run": t.get("run"),
            }
            rows.append(rec)
        direct = [r for r in rows[:2]]
        runs.append({
            "stamp": stamp,
            "rows": rows,
            "all_median": {
                "seconds": med([r["seconds"] for r in rows]),
                "http_ms": med([r["http_ms"] for r in rows]),
                "total_ms": med([r["total_ms"] for r in rows]),
                "wall_ms": med([r["wall_ms"] for r in rows]),
                "enqueue_to_worker_ms": med([r["enqueue_to_worker_ms"] for r in rows]),
                "warm_ask_ms": med([r["warm_ask_ms"] for r in rows]),
                "provider_ms": med([r["provider_ms"] for r in rows]),
                "room_ms": med([r["room_ms"] for r in rows]),
                "prepost_residual_ms": med([r["prepost_residual_ms"] for r in rows]),
                "host_total_ms": med([r["host_total_ms"] for r in rows]),
                "provider_share_pct": med([r["provider_share_pct"] for r in rows]),
                "host_share_pct": med([r["host_share_pct"] for r in rows]),
                "warm_boot_ms": rows[0]["warm_boot_ms"],
            },
            "direct_rows_le_4s_server": sum(1 for r in direct if r["seconds"] is not None and r["seconds"] <= 4.0),
            "direct_rows_le_4s_http": sum(1 for r in direct if r["http_seconds"] is not None and r["http_seconds"] <= 4.0),
            "all_rows_le_4s_http": sum(1 for r in rows if r["http_seconds"] is not None and r["http_seconds"] <= 4.0),
            "provider_bound_rows": sum(1 for r in rows if r["provider_bound_e0195"]),
            "direct_median": {
                "seconds": med([r["seconds"] for r in direct]),
                "http_ms": med([r["http_ms"] for r in direct]),
                "total_ms": med([r["total_ms"] for r in direct]),
                "enqueue_to_worker_ms": med([r["enqueue_to_worker_ms"] for r in direct]),
                "warm_ask_ms": med([r["warm_ask_ms"] for r in direct]),
                "provider_ms": med([r["provider_ms"] for r in direct]),
                "room_ms": med([r["room_ms"] for r in direct]),
                "prepost_residual_ms": med([r["prepost_residual_ms"] for r in direct]),
                "host_total_ms": med([r["host_total_ms"] for r in direct]),
                "provider_share_pct": med([r["provider_share_pct"] for r in direct]),
            },
        })
    out = {
        "schema": "t268-m1-latency-analysis-v1",
        "source": "saved result.json rows telemetry embeds; no live calls; no active data touched",
        "threshold": "M1 warm direct chat <=4.0s server/http; warm_boot_ms is daemon boot metadata and is not added to per-request total; M1 remains PARTIAL because all three fresh rows 080039 >4s",
        "formulas": {
            "total_ms": "enqueued_at -> telemetry now (includes enqueue_to_worker + wall)",
            "wall_ms": "accept-run started -> telemetry just before write (includes warm_ask + pre/post host residual; excludes telemetry write)",
            "warm_ask_ms": "warm_room.py --ask client stopwatch (provider + room)",
            "room_ms": "warm_ask_ms - provider_ms (host/tool/IPC residual inside warm ask; not pure CPU)",
            "prepost_residual_ms": "wall_ms - warm_ask_ms (accept-run pre-warm setup + post-warm accept/finalization; not split further in saved telemetry)",
            "http_seconds": "headless client HTTP duration; includes room_ui enqueue/return overhead",
            "warm_boot_ms": "warm.json boot_ms metadata (daemon boot already complete before ask; constant per run; not added to row total)",
            "provider_bound_e0195": "provider_ms >=2500 or provider_ms/total_ms >=60% (prior E-0195 rule); this is diagnostic, not a threshold change",
        },
        "runs": runs,
        "conclusion": {
            "080039": "3/3 runtime PASS, strict 3/3 PASS; server 6.0/5.9/7.1s, HTTP 6.08/5.89/7.13s -> M1 NOT MET. Provider 2.0/2.744/2.224s; host_total=total-provider 3.56/2.669/4.44s (median 3.56s; host share 64.0/49.3/66.6%). Enqueue 1.428/1.007/0.786s; wall-warm_ask 1.787/1.336/1.510s; room 0.345/0.326/2.144s. 1/3 provider-bound by E-0195 (row2 provider 2744>=2500); 2/3 host+provider; host share >=49% in every row. No single component to safely optimize; dominant sum is host+provider.",
            "073233": "4.5/6.9/38.3s; count outlier 38.3 has wall 37.527s while warm_ask 3.477s (post-warm residual ~34s; historical outlier; T-267 finalization separation later; not current typical). Provider 1.51-3.972s; 1/3 provider-bound (row2 3972/6583=60.3%).",
            "071244": "3.4/4.7/6.2s; provider 1.784/2.280/1.852s; enqueue 0.509/0.506/0.444; wall-warm_ask 0.693/1.492/1.382; 0/3 provider-bound; row1 only <=4s; strict count row3 FAIL (pre-T-264).",
            "trend": "080039 vs 071244: enqueue median 506->1007ms; wall-warm_ask median 1382? ->1510ms; provider median 1852->2224ms; room direct ~170-201 ->326-345ms; warm_boot 4552->6762ms (daemon metadata, not per-ask). 073233 count outlier shows post-warm residual can dominate; 080039 no 38s outlier. Host is elevated but provider and host overlap; 3 samples cannot separate ambient load/scheduler from code.",
            "limits": "Only 3 fresh rows; ambient host/load and model/provider variance; saved telemetry does not split enqueue into room_ui prep vs PowerShell startup vs accept-run prelude, nor wall-warm_ask into pre-warm vs accept vs finish; warm_boot is not per-request; do not compare percentile on n=3.",
        },
    }
    out_path = Path(__file__).with_name("latency-analysis.json")
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for run in runs:
        print("\n", run["stamp"], "median", run["all_median"])
        for r in run["rows"]:
            print(r["index"], "s", r["seconds"], "http", r["http_seconds"], "total", r["total_ms"], "enq", r["enqueue_to_worker_ms"], "warm", r["warm_ask_ms"], "prov", r["provider_ms"], "room", r["room_ms"], "prepost", r["prepost_residual_ms"], "host_total", r["host_total_ms"], "prov%", r["provider_share_pct"], "E0195", r["provider_bound_e0195"], "boot", r["warm_boot_ms"])


if __name__ == "__main__":
    main()
