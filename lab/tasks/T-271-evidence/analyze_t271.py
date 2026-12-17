#!/usr/bin/env python3
"""T-271 / E-0210 default-vs-low reasoning_effort pilot analysis (saved rows only)."""
from __future__ import annotations

import json
import re
import statistics
from pathlib import Path

EV = Path(__file__).resolve().parent
RAW = EV / "raw"
STAMPS = {"A0": "20261217-085143", "P1": "20261217-085334"}
PHASE_RE = re.compile(r"profile\s+(\w+)\s+t=(\d+)\s+ms")


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 1) if xs else None


def last_phases(path):
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.exists() else []
    chunks = []; cur = {}
    for line in lines:
        m = PHASE_RE.search(line)
        if not m: continue
        name, val = m.group(1), int(m.group(2))
        if name == "after_stream_start" and cur:
            chunks.append(cur); cur = {}
        cur[name] = val
    if cur: chunks.append(cur)
    return chunks[-1] if chunks else {}


def load(arm):
    d = RAW / arm / STAMPS[arm]
    data = json.loads((d / "result.json").read_text(encoding="utf-8-sig"))
    rows = []
    for i, r in enumerate(data["rows"], 1):
        t = r.get("telemetry") or {}
        ph = last_phases(d / f"task-{i}-accept-debug.log")
        row = {
            "index": i, "question_id": r.get("question_id"), "task": r.get("task"),
            "verdict": r.get("verdict"), "kind": r.get("kind"), "calls": r.get("calls"),
            "seconds": r.get("seconds"), "http_seconds": r.get("http_seconds"),
            "answer": r.get("answer"), "answer_nonempty": bool(str(r.get("answer") or "").strip()),
            "service_marker": any(m in str(r.get("answer") or "") for m in ("TOOL ", "DONE ", "BLOCKED ")),
            "reasoning_effort": t.get("reasoning_effort"),
            "total_ms": t.get("total_ms"), "wall_ms": t.get("wall_ms"),
            "enqueue_ms": t.get("enqueue_to_worker_ms"), "warm_ask_ms": t.get("warm_ask_ms"),
            "provider_ms": t.get("provider_ms"), "room_ms": t.get("room_ms"),
            "warm_boot_ms": t.get("warm_boot_ms"),
            "wall_minus_warm_ask_ms": (t.get("wall_ms") - t.get("warm_ask_ms")) if t.get("wall_ms") is not None and t.get("warm_ask_ms") is not None else None,
            "host_total_ms": (t.get("total_ms") - t.get("provider_ms")) if t.get("total_ms") is not None and t.get("provider_ms") is not None else None,
            "output_tokens": t.get("output_tokens"), "reasoning_tokens": t.get("reasoning_tokens"),
            "usage": r.get("usage"),
            "phases_ms": ph,
            "phase_deltas": {
                "stream_to_preflight": ph.get("after_preflight", 0) - ph.get("after_stream_start", 0) if ph.get("after_preflight") is not None and ph.get("after_stream_start") is not None else None,
                "prewarm_ms": ph.get("before_warm"),
                "before_to_after_warm": ph.get("after_warm", 0) - ph.get("before_warm", 0) if ph.get("after_warm") is not None and ph.get("before_warm") is not None else None,
                "after_warm_to_accept": ph.get("after_accept", 0) - ph.get("after_warm", 0) if ph.get("after_accept") is not None and ph.get("after_warm") is not None else None,
                "after_accept_to_finish": ph.get("after_finish", 0) - ph.get("after_accept", 0) if ph.get("after_finish") is not None and ph.get("after_accept") is not None else None,
                "after_finish_ms": ph.get("after_finish"),
            },
        }
        rows.append(row)
    keys = ["seconds", "http_seconds", "total_ms", "wall_ms", "enqueue_ms", "warm_ask_ms", "provider_ms", "room_ms", "host_total_ms", "wall_minus_warm_ask_ms"]
    return {"arm": arm, "stamp": STAMPS[arm], "rows": rows,
            "median": {k: med([x[k] for x in rows]) for k in keys},
            "provider_ms": [x["provider_ms"] for x in rows],
            "total_ms": [x["total_ms"] for x in rows],
            "seconds": [x["seconds"] for x in rows],
            "all_pass": all(x["verdict"] == "PASS" for x in rows),
            "all_kind_ok": all(x["kind"] == "ok" for x in rows),
            "all_calls1": all(x["calls"] == 1 for x in rows),
            "all_answer_nonempty": all(x["answer_nonempty"] for x in rows),
            "any_service_marker": any(x["service_marker"] for x in rows),
            "reasoning_effort_values": sorted({str(x["reasoning_effort"]) for x in rows}),
            "all_le_4_server": all(x["seconds"] is not None and x["seconds"] <= 4.0 for x in rows),
            "rows_le_4_server": sum(1 for x in rows if x["seconds"] is not None and x["seconds"] <= 4.0),
            "output_tokens_values": [x["output_tokens"] for x in rows],
            "reasoning_tokens_values": [x["reasoning_tokens"] for x in rows],
            "reasoning_tokens_none_count": sum(1 for x in rows if x["reasoning_tokens"] is None),
            "output_tokens_sum": sum(x["output_tokens"] or 0 for x in rows),
            "reasoning_tokens_known_sum": sum(x["reasoning_tokens"] or 0 for x in rows),
            "median_phase": {k: med([x["phase_deltas"].get(k) for x in rows]) for k in ("stream_to_preflight", "prewarm_ms", "before_to_after_warm", "after_warm_to_accept", "after_accept_to_finish", "after_finish_ms")},
    }


def main():
    a0 = load("A0"); p1 = load("P1")
    paired = []
    for i in range(4):
        a, p = a0["rows"][i], p1["rows"][i]
        paired.append({
            "pair": i + 1, "prompt": a["task"],
            "a0_provider_ms": a["provider_ms"], "p1_provider_ms": p["provider_ms"],
            "provider_delta_p1_minus_a0_ms": (p["provider_ms"] - a["provider_ms"]) if p["provider_ms"] is not None and a["provider_ms"] is not None else None,
            "a0_total_ms": a["total_ms"], "p1_total_ms": p["total_ms"],
            "total_delta_p1_minus_a0_ms": (p["total_ms"] - a["total_ms"]) if p["total_ms"] is not None and a["total_ms"] is not None else None,
            "a0_seconds": a["seconds"], "p1_seconds": p["seconds"],
            "p1_provider_lower": p["provider_ms"] < a["provider_ms"] if p["provider_ms"] is not None and a["provider_ms"] is not None else None,
        })
    auto_guards = {
        "a0_runtime_format": a0["all_pass"] and a0["all_kind_ok"] and a0["all_calls1"] and a0["all_answer_nonempty"] and not a0["any_service_marker"] and a0["reasoning_effort_values"] == ["None"],
        "p1_runtime_format": p1["all_pass"] and p1["all_kind_ok"] and p1["all_calls1"] and p1["all_answer_nonempty"] and not p1["any_service_marker"] and p1["reasoning_effort_values"] == ["low"],
    }
    quality = json.loads((EV / "quality-review.json").read_text(encoding="utf-8")) if (EV / "quality-review.json").exists() else None
    manual_pass = bool(quality and quality.get("prereg_quality_guard_satisfied") is True)
    manual_substantive_pass = bool(quality and quality.get("manual_quality_pass_substantive") is True)
    provider_ratio = round(p1["median"]["provider_ms"] / a0["median"]["provider_ms"], 3) if a0["median"]["provider_ms"] else None
    lower_count = sum(1 for x in paired if x["p1_provider_lower"])
    total_lower = p1["median"]["total_ms"] < a0["median"]["total_ms"]
    signal = bool(all(auto_guards.values()) and manual_pass and provider_ratio is not None and provider_ratio <= 0.75 and lower_count >= 3 and total_lower)
    out = {
        "schema": "t271-m1-provider-effort-v1",
        "prereg": "E-0210 lab/prereg/M1-PROVIDER-EFFORT-R1.json",
        "order": "A0 then P1; 4 rows each; same two prompts x2; temp 8792/8797+lock; HERNESS_ACCEPT_PROFILE=1; no retries; A0 first setup path error before any rows; A0 run and P1 each executed once",
        "A0": a0, "P1": p1, "paired": paired,
        "provider_median_ratio_p1_over_a0": provider_ratio,
        "paired_p1_lower_provider_count": lower_count,
        "total_median_lower_p1": total_lower,
        "automatic_guards": auto_guards,
        "manual_quality_pass": manual_pass,
        "manual_quality_pass_substantive": manual_substantive_pass,
        "pilot_signal": signal,
        "decision": {
            "pilot_signal": signal,
            "rule": "E-0210 pilot signal requires all guards pass AND provider median(P1)<=0.75*A0 AND >=3/4 paired rows lower provider AND total median(P1)<A0",
            "call": "pilot signal -> larger separate prereg only" if signal else "NO PILOT SIGNAL: reject reasoning_effort=low for now; default unchanged; M1 PARTIAL; no rollout; consider separate host worker/Python launcher only under its own prereg",
            "m1": "PARTIAL",
            "provider_median_a0_ms": a0["median"]["provider_ms"], "provider_median_p1_ms": p1["median"]["provider_ms"],
            "provider_median_ratio": provider_ratio, "paired_lower_provider": lower_count,
            "total_median_a0_ms": a0["median"]["total_ms"], "total_median_p1_ms": p1["median"]["total_ms"],
            "all_guards_pass": all(auto_guards.values()) and manual_pass,
            "quality_note": "manual review recorded in quality-review.json; substantive pass, but reviewer not independent/blind -> prereg quality guard not satisfied; latency signal also fails",
        },
    }
    (EV / "analysis.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("A0", a0["median"], "P1", p1["median"])
    print("paired", paired)
    print("ratio", provider_ratio, "lower", lower_count, "auto", auto_guards, "manual", manual_pass, "signal", signal)


if __name__ == "__main__":
    main()
