"""T-282: compare saved r-typo-short runs and bounded confirmation, offline."""
from __future__ import annotations
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from bin import accept

EV = Path(__file__).resolve().parent
RUNS = {
    "old_20261217-093834": EV / "raw-old",
    "fresh_20261217-104709": EV / "raw-fresh",
    "confirmation_20261217-165455": EV / "raw-confirmation" / "20261217-165455",
}


def read_row(run_dir: Path, qid: str = "r-typo-short"):
    result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
    rows = result.get("rows", [])
    row = next(r for r in rows if r.get("question_id") == qid)
    return result, row


def read_stream(path: Path):
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            v = json.loads(line)
        except ValueError:
            continue
        if isinstance(v, dict):
            out.append(v)
    return out


def analyze(qid="r-typo-short", stream_index=2):
    output = {}
    for label, run_dir in RUNS.items():
        result, row = read_row(run_dir, qid)
        stream_file = run_dir / (f"stream-{stream_index}.jsonl" if label != "confirmation_20261217-165455" else "stream-1.jsonl")
        journal_file = run_dir / (f"journal-{stream_index}.bin" if label != "confirmation_20261217-165455" else "journal-1.bin")
        events = read_stream(stream_file)
        counts = {}
        for e in events:
            counts[e.get("type")] = counts.get(e.get("type"), 0) + 1
        llm_starts = [e.get("call") for e in events if e.get("type") == "llm_start"]
        tool_calls = [{"name": e.get("name"), "args": e.get("args")} for e in events if e.get("type") == "tool_call"]
        tool_results = [{"name": e.get("name"), "ok": e.get("ok")} for e in events if e.get("type") == "tool_result"]
        usage_events = [e for e in events if e.get("type") == "usage"]
        done_events = [e for e in events if e.get("type") == "done"]
        recs, tail, probs = accept.parse_journal(journal_file.read_bytes())
        j_events = accept.events(recs)
        model_replies = [p for k, p in recs if k == 1 and isinstance(p, str) and p.startswith("model/reply ")]
        tool_calls_j = [(k, p) for k, p in j_events if k == "tool/call"]
        usage_steps = []
        for k, p in recs:
            if k == 1 and isinstance(p, str) and p.startswith("usage "):
                d = json.loads(p[6:])
                usage_steps.append({"step": d.get("step"), "usage": (d.get("metrics") or {}).get("usage")})
        output[label] = {
            "row": {k: row.get(k) for k in ("question_id", "task", "answer", "verdict", "kind", "seconds", "calls")},
            "telemetry": {k: (row.get("telemetry") or {}).get(k) for k in ("run", "model", "reasoning_effort", "calls", "provider_ms", "room_ms", "warm_ask_ms", "wall_ms", "first_feedback_ms", "output_tokens", "reasoning_tokens")},
            "usage_summary": row.get("usage"),
            "stream": {"counts": counts, "llm_start_calls": llm_starts, "tool_calls": tool_calls, "tool_results": tool_results, "usage_events": len(usage_events), "done_verdict": done_events[-1].get("verdict") if done_events else None, "done_seconds": done_events[-1].get("seconds") if done_events else None},
            "journal": {"records": len(recs), "complete": getattr(recs, "complete", tail == 0 and not probs), "tail": tail, "problems": probs, "model_replies": len(model_replies), "tool_calls": len(tool_calls_j), "usage_steps": usage_steps, "step_errors": [p for k, p in j_events if k == "step/error"], "run_end_present": any(k == "run/end" for k, p in j_events)},
        }
    return output


def main():
    out = analyze()
    (EV / "analysis.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = []
    for label, d in out.items():
        lines.append(f"=== {label}")
        lines.append(f"row verdict={d['row']['verdict']} kind={d['row']['kind']} seconds={d['row']['seconds']} calls={d['row']['calls']} answer={d['row']['answer']!r}")
        lines.append(f"telemetry model={d['telemetry']['model']} reasoning_effort={d['telemetry']['reasoning_effort']} calls={d['telemetry']['calls']} provider_ms={d['telemetry']['provider_ms']} room_ms={d['telemetry']['room_ms']} output_tokens={d['telemetry']['output_tokens']} reasoning_tokens={d['telemetry']['reasoning_tokens']}")
        lines.append(f"stream counts={d['stream']['counts']} llm_start_calls={d['stream']['llm_start_calls']} tool_calls={d['stream']['tool_calls']} tool_results={d['stream']['tool_results']} done={d['stream']['done_verdict']} usage_events={d['stream']['usage_events']}")
        lines.append(f"journal model_replies={d['journal']['model_replies']} tool_calls={d['journal']['tool_calls']} usage_steps={[(u['step'], (u['usage'] or {}).get('output_tokens')) for u in d['journal']['usage_steps']]} step_errors={d['journal']['step_errors']} run_end={d['journal']['run_end_present']}")
    (EV / "analysis.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
