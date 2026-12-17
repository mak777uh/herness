"""T-295 / BUG-026: audit reported calls vs stream/journal/model-round counters."""
from __future__ import annotations
import json, sys
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from bin import accept, room_ui, telemetry  # noqa: E402

out = {"schema": "herness.t295.calls-audit.v1", "sources": {}, "rows": {}}
for label, base, ids in (
    ("T-288", ROOT / "lab/tasks/T-288-evidence/per-question", ["U01", "U02", "U03", "U04", "U05", "U06"]),
    ("T-292", ROOT / "lab/tasks/T-292-evidence/per-question", ["U07", "U08", "U09", "U10", "U11", "U12"]),
):
    out["sources"][label] = str(base.relative_to(ROOT)).replace("\\", "/")
    for u in ids:
        row = json.loads((base / f"row-{u}.json").read_text(encoding="utf-8"))
        tel = json.loads((base / f"telemetry-{u}.json").read_text(encoding="utf-8"))
        stream = [json.loads(l) for l in (base / f"stream-{u}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        journal = base / f"journal-{u}.bin"
        records, _tail, _problems = accept.parse_journal(journal.read_bytes())
        events = accept.events(records)
        reported = row.get("calls")
        tel_reported = tel.get("calls")
        usage = sum(1 for k, x in events if k == "usage")
        toolcalls = sum(1 for k, x in events if k == "tool/call")
        toolresults = sum(1 for k, x in events if k == "tool/result")
        llm = sum(1 for e in stream if e.get("type") == "llm_start")
        stc = sum(1 for e in stream if e.get("type") == "tool_call")
        ro = out["rows"].setdefault(u, {})
        ro[label] = {
            "runtime": f"{row.get('verdict')}/{row.get('kind')}",
            "reported_calls": reported,
            "telemetry_calls": tel_reported,
            "journal_usage_events": usage,
            "journal_tool_call_events": toolcalls,
            "journal_tool_result_events": toolresults,
            "stream_llm_start": llm,
            "stream_tool_call": stc,
            "current_room_ui_calls": None,
            "current_telemetry_calls": None,
            "derived_calls_max_usage_toolcalls": max(usage, toolcalls),
            "toolcalls_mismatch_reported": reported != toolcalls,
            "undercount_mismatch_reported_vs_expected": reported != max(usage, toolcalls),
            "seconds": row.get("seconds"),
        }

# Current-code values for stalled rows (pre/post fix evidence).
for u, base in (("U06", ROOT / "lab/tasks/T-288-evidence/per-question"), ("U09", ROOT / "lab/tasks/T-292-evidence/per-question")):
    journal = base / f"journal-{u}.bin"
    label = "T-288" if u == "U06" else "T-292"
    out["rows"][u][label]["current_room_ui_calls"] = room_ui.aggregate_metrics(journal).get("calls")
    out["rows"][u][label]["current_telemetry_calls"] = telemetry._usage_and_provider(journal).get("calls")
# Current values for all rows (room_ui/telemetry) to show unchanged normal rows.
for label, base, ids in (
    ("T-288", ROOT / "lab/tasks/T-288-evidence/per-question", ["U01", "U02", "U03", "U04", "U05", "U06"]),
    ("T-292", ROOT / "lab/tasks/T-292-evidence/per-question", ["U07", "U08", "U09", "U10", "U11", "U12"]),
):
    for u in ids:
        journal = base / f"journal-{u}.bin"
        out["rows"][u][label]["current_room_ui_calls"] = room_ui.aggregate_metrics(journal).get("calls")
        out["rows"][u][label]["current_telemetry_calls"] = telemetry._usage_and_provider(journal).get("calls")
stalled = []
for u in ("U06", "U09"):
    for label in out["rows"][u]:
        r = out["rows"][u][label]
        stalled.append({"u": u, "label": label, "reported": r["reported_calls"], "room_ui": r["current_room_ui_calls"],
                        "telemetry": r["current_telemetry_calls"], "toolcalls": r["journal_tool_call_events"],
                        "usage": r["journal_usage_events"], "llm_start": r["stream_llm_start"]})
out["summary"] = {
    "mismatches_reported_vs_expected": [{"u": u, "label": label, "reported": r["reported_calls"], "expected_max_usage_toolcalls": r["derived_calls_max_usage_toolcalls"]}
                                       for u in out["rows"] for label, r in out["rows"][u].items() if r["undercount_mismatch_reported_vs_expected"]],
    "direct_no_tool_U03": "reported 1 == usage 1, toolcalls 0: legitimate direct model round, not an undercount",
    "stalled_current_values": stalled,
    "current_room_ui_mismatches": [{"u": u, "label": label, "got": r["current_room_ui_calls"], "want": r["derived_calls_max_usage_toolcalls"]}
                                   for u in out["rows"] for label, r in out["rows"][u].items()
                                   if r["current_room_ui_calls"] != r["derived_calls_max_usage_toolcalls"]],
    "current_telemetry_mismatches": [{"u": u, "label": label, "got": r["current_telemetry_calls"], "want": r["derived_calls_max_usage_toolcalls"]}
                                     for u in out["rows"] for label, r in out["rows"][u].items()
                                     if r["current_telemetry_calls"] != r["derived_calls_max_usage_toolcalls"]],
    "all_other_rows_reported_eq_usage_eq_toolcalls": all(
        r["reported_calls"] == r["journal_usage_events"] for u in out["rows"] for label, r in out["rows"][u].items() if u not in ("U06", "U09")
    ) if False else "see rows",
    "root_cause": "room_ui.aggregate_metrics and telemetry._usage_and_provider count usage events; stalled loop breaks on STALL_STOP after recording tool/call+tool/result but before the post-step usage event, so one model/tool round is missing in usage count. PASS rows with final answer rounds remain calls=toolcalls because this metric counts tool rounds (docs BIG-TASKS-T157); direct no-tool asks have one usage event and calls=1.",
    "expected_after_fix": "calls = max(usage-bearing rounds, journal tool/call events) => U09 21, U06 12; all other rows unchanged.",
}
EV.joinpath("calls-audit.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
lines = ["T-295 calls audit"]
for label in out["sources"]:
    for u in (("U01","U02","U03","U04","U05","U06") if label == "T-288" else ("U07","U08","U09","U10","U11","U12")):
        r = out["rows"][u][label]
        lines.append(f"{label} {u} {r['runtime']} reported={r['reported_calls']} tel={r['telemetry_calls']} room_ui={r['current_room_ui_calls']} telemetry_now={r['current_telemetry_calls']} usage={r['journal_usage_events']} toolcalls={r['journal_tool_call_events']} llm_start={r['stream_llm_start']} tool_stream={r['stream_tool_call']} sec={r['seconds']} mismatch={r['undercount_mismatch_reported_vs_expected']}")
lines.append(json.dumps(out["summary"], ensure_ascii=False))
EV.joinpath("calls-audit.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines[-8:]))
