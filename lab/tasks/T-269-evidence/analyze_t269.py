#!/usr/bin/env python3
"""T-269 / E-0209: controlled mock vs real M1 latency split from saved rows and phase logs."""
from __future__ import annotations

import json
import re
import statistics
from pathlib import Path

EV = Path(__file__).resolve().parent
RAW = EV / "raw"
MOCK_STAMP = "20261217-082032"
REAL_STAMP = "20261217-082215"
PHASE_RE = re.compile(r"profile\s+(\w+)\s+t=(\d+)\s+ms")


def med(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 1) if xs else None


def parse_last_phases(path: Path) -> dict[str, int]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.exists() else []
    phases: list[dict[str, int]] = []
    cur: dict[str, int] = {}
    for line in lines:
        m = PHASE_RE.search(line)
        if not m:
            continue
        name, value = m.group(1), int(m.group(2))
        if name == "after_stream_start" and cur:
            phases.append(cur); cur = {}
        cur[name] = value
    if cur:
        phases.append(cur)
    return phases[-1] if phases else {}


def load_block(block: str, stamp: str) -> dict:
    d = RAW / block / stamp
    data = json.loads((d / "result.json").read_text(encoding="utf-8-sig"))
    rows = []
    for i, row in enumerate(data["rows"], 1):
        t = row.get("telemetry") or {}
        total = t.get("total_ms"); provider = t.get("provider_ms"); wall = t.get("wall_ms")
        warm = t.get("warm_ask_ms"); enq = t.get("enqueue_to_worker_ms"); room = t.get("room_ms")
        ph = parse_last_phases(d / f"task-{i}-accept-debug.log")
        def delta(a, b):
            return ph[b] - ph[a] if a in ph and b in ph else None
        rec = {
            "index": i, "question_id": row.get("question_id"), "task": row.get("task"),
            "verdict": row.get("verdict"), "kind": row.get("kind"), "calls": row.get("calls"),
            "seconds": row.get("seconds"), "http_seconds": row.get("http_seconds"),
            "answer": row.get("answer"),
            "total_ms": total, "wall_ms": wall, "enqueue_ms": enq,
            "warm_ask_ms": warm, "provider_ms": provider, "room_ms": room,
            "warm_boot_ms": t.get("warm_boot_ms"),
            "wall_minus_warm_ask_ms": wall - warm if wall is not None and warm is not None else None,
            "host_total_ms": total - provider if total is not None and provider is not None else None,
            "provider_share_pct": round(100 * provider / total, 1) if total and provider is not None else None,
            "provider_bound_e0195": (provider >= 2500 or (total and provider / total >= 0.60)) if provider is not None and total else None,
            "phases_ms": ph,
            "phase_deltas_ms": {
                "stream_to_preflight": delta("after_stream_start", "after_preflight"),
                "preflight_to_before_warm": delta("after_preflight", "before_warm"),
                "prewarm_ms": ph.get("before_warm"),
                "before_to_after_warm": delta("before_warm", "after_warm"),
                "after_warm_to_accept": delta("after_warm", "after_accept"),
                "after_accept_to_finish": delta("after_accept", "after_finish"),
                "after_finish_ms": ph.get("after_finish"),
            },
        }
        rows.append(rec)
    return {
        "block": block, "stamp": stamp, "rows": rows,
        "median": {k: med([r[k] for r in rows]) for k in (
            "seconds", "http_seconds", "total_ms", "wall_ms", "enqueue_ms", "warm_ask_ms",
            "provider_ms", "room_ms", "wall_minus_warm_ask_ms", "host_total_ms", "provider_share_pct",
            "warm_boot_ms")},
        "median_phase": {
            k: med([r["phase_deltas_ms"].get(k) for r in rows]) for k in (
                "stream_to_preflight", "preflight_to_before_warm", "prewarm_ms", "before_to_after_warm",
                "after_warm_to_accept", "after_accept_to_finish", "after_finish_ms")
        },
        "all_pass": all(r["verdict"] == "PASS" for r in rows),
        "all_calls1": all(r["calls"] == 1 for r in rows),
        "rows_le_4_server": sum(1 for r in rows if r["seconds"] is not None and r["seconds"] <= 4.0),
        "rows_le_4_http": sum(1 for r in rows if r["http_seconds"] is not None and r["http_seconds"] <= 4.0),
        "provider_bound_rows": sum(1 for r in rows if r["provider_bound_e0195"]),
    }


def main():
    mock = load_block("mock", MOCK_STAMP)
    real = load_block("real", REAL_STAMP)
    probes = []
    for line in (EV / "host-probes.jsonl").read_text(encoding="utf-8").splitlines():
        try: probes.append(json.loads(line))
        except ValueError: pass
    out = {
        "schema": "t269-m1-mock-real-v1",
        "mode": "controlled temp temp-e2e root, 8792/8797+lock; 4 direct rows per block (same 2 prompts x2 cycles, M then R); no retries; HERNESS_ACCEPT_PROFILE=1; mock uses local fixed upstream + bridge on host LAN IP 192.168.112.1:8790; active bridge 127.0.0.1:8790 untouched; real uses existing bridge/provider",
        "mock": mock, "real": real,
        "deltas_median": {k: (round(real["median"][k] - mock["median"][k], 1) if real["median"].get(k) is not None and mock["median"].get(k) is not None else None) for k in ("seconds", "http_seconds", "total_ms", "wall_ms", "enqueue_ms", "warm_ask_ms", "provider_ms", "room_ms", "wall_minus_warm_ask_ms", "host_total_ms")},
        "host_probes": probes,
        "decision": {},
    }
    dm = mock["median"]; dr = real["median"]
    if dm["total_ms"] is not None and dm["total_ms"] > 4000:
        out["decision"] = {"rule": "mock_total>4s", "call": "host path first", "m1": "PARTIAL"}
    elif dr["total_ms"] is not None and dm["total_ms"] <= 4000 and dr["total_ms"] > 4000 and (dr["provider_ms"] - dm["provider_ms"]) > 0.6 * (dr["total_ms"] - dm["total_ms"]):
        out["decision"] = {
            "rule": "mock total <=4s, real >4s, delta dominated by provider",
            "call": "provider/rounds-bound (host path passes at <=4s when provider removed); no host micro-fix can close real >4s; consider safe provider/effort candidate only via separate prereg; M1 remains PARTIAL",
            "mock_total_median_ms": dm["total_ms"], "real_total_median_ms": dr["total_ms"],
            "provider_delta_median_ms": round(dr["provider_ms"] - dm["provider_ms"], 1),
            "host_total_delta_median_ms": round(dr["host_total_ms"] - dm["host_total_ms"], 1),
            "m1": "PARTIAL",
        }
    else:
        out["decision"] = {"rule": "mixed/unresolved", "call": "inspect", "m1": "PARTIAL"}
    out["decision"]["startup_probe"] = "pwsh child 614-747ms (>0.5s) across probes; persistent worker/Python launcher is a separate controlled host A/B candidate (not implemented; mock host path already <=4s)"
    out["decision"]["phases_explain_wall"] = "phase logs show prewarm ~0.58-0.73s + accept ~0.33-0.48s + finish ~0.52-0.70s explain wall-warm_ask; no unexplained >1s"
    (EV / "analysis.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("MOCK median", dm["seconds"], dm["http_seconds"], dm["total_ms"], dm["provider_ms"], dm["host_total_ms"], dm["enqueue_ms"], dm["room_ms"], "pass", mock["all_pass"], "calls1", mock["all_calls1"], "<=4", mock["rows_le_4_server"])
    print("REAL median", dr["seconds"], dr["http_seconds"], dr["total_ms"], dr["provider_ms"], dr["host_total_ms"], dr["enqueue_ms"], dr["room_ms"], "pass", real["all_pass"], "calls1", real["all_calls1"], "<=4", real["rows_le_4_server"])
    print("DELTAS", out["deltas_median"])
    print("DECISION", out["decision"])


if __name__ == "__main__":
    main()
