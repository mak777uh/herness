"""T-285/E-0212 dev analysis: raw answers -> parsed slots -> T-266 validator, per-parent caps."""
from __future__ import annotations
import json, sys, hashlib
from pathlib import Path
ROOT = Path(r"C:\111\herness")
EV = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from core.b1_slot_contract import parse_slot_answer, synthesize_from_answers  # noqa: E402

raw_dir = next((p for p in (EV / "raw-dev").iterdir() if p.is_dir() and (p / "result.json").exists()))
result = json.loads((raw_dir / "result.json").read_text(encoding="utf-8"))
plans = json.loads((EV / "plans.json").read_text(encoding="utf-8"))
sources = json.loads((EV / "sources-snapshot.json").read_text(encoding="utf-8"))["sources"]
rows = {r["question_id"]: r for r in result["rows"]}
out = {"stamp": raw_dir.name, "result_path": str(raw_dir / "result.json"), "rows": {}, "parents": {}, "stop_conditions": [], "caps": {"calls_per_parent": 48, "seconds_per_parent": 300}}
for qid, row in rows.items():
    parsed = parse_slot_answer(row.get("answer", ""))
    out["rows"][qid] = {
        "verdict": row.get("verdict"), "kind": row.get("kind"), "calls": row.get("calls"),
        "seconds": row.get("seconds"), "first_feedback_ms": row.get("first_feedback_ms"),
        "answer_len": len(row.get("answer", "")), "answer_head": row.get("answer", "")[:300],
        "telemetry": {k: (row.get("telemetry") or {}).get(k) for k in ("run", "calls", "provider_ms", "room_ms", "warm_ask_ms", "warm_boot_ms", "output_tokens", "reasoning_tokens")},
        "slot_parse": {"ok": parsed.get("ok"), "errors": parsed.get("errors"), "slots_seen": len(parsed.get("slots") or [])},
    }
    if row.get("verdict") != "PASS":
        out["stop_conditions"].append({"question_id": qid, "reason": f"row verdict={row.get('verdict')} kind={row.get('kind')} answer={row.get('answer','')[:120]}"})
for parent in plans:
    name = parent["parent"]; plan = parent["plan"]; subtasks = plan["subtasks"]
    subanswers = []
    for i, st in enumerate(subtasks):
        qid = f"{name.lower()}-part-{i+1}-slots"
        row = rows[qid]
        verdict = str(row.get("verdict", "")).upper()
        answer = row.get("answer", "")
        if verdict == "PASS":
            stop = "done"
        elif "обрезан" in answer:
            stop = "truncated"
        else:
            stop = "error"
        subanswers.append({"subtask_id": st["id"], "verdict": verdict, "answer": answer, "stop_reason": stop,
                           "calls": row.get("calls"), "seconds": row.get("seconds"), "question_id": qid})
    synth = synthesize_from_answers(plan, subanswers, sources)
    calls = sum(int(r.get("calls") or 0) for r in [rows.get(f"{name.lower()}-part-{i+1}-slots") for i in range(len(subtasks))])
    seconds = round(sum(float(r.get("seconds") or 0) for r in [rows.get(f"{name.lower()}-part-{i+1}-slots") for i in range(len(subtasks))]), 1)
    out["parents"][name] = {
        "base_verdict": synth.get("base_verdict"), "slot_verdict": synth.get("verdict"),
        "host_only_scope": synth.get("verdict_scope"), "semantic_review_required": synth.get("semantic_review_required"),
        "semantic_verdict": synth.get("semantic_verdict"), "calls_sum": calls, "seconds_sum": seconds,
        "caps_ok": calls <= 48 and seconds <= 300, "slot_validation": synth.get("slot_validation"),
        "slot_parse": synth.get("slot_parse"), "slot_errors": synth.get("slot_errors"),
        "unfilled": synth.get("unfilled"), "slots_count": len(synth.get("slots") or []),
        "subanswers": synth.get("subanswers"), "answer": synth.get("answer"),
    }
    if calls > 48 or seconds > 300:
        out["stop_conditions"].append({"parent": name, "reason": f"cap exceeded calls={calls} seconds={seconds}"})
    if not (synth.get("slot_validation") or {}).get("valid"):
        out["stop_conditions"].append({"parent": name, "reason": "host slot validation valid=false / unfilled or missing slots"})
out["stop_conditions_count"] = len(out["stop_conditions"])
out["accepted_host_slots"] = sum(1 for p in out["parents"].values() if p.get("slot_verdict") == "PASS" and p.get("base_verdict") == "PASS")
out["accepted_count_old"] = 0
out["dev_posthoc"] = True
out["heldout"] = False
out["rollout_claim"] = False
(EV / "dev-analysis.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
lines = [f"stamp={raw_dir.name}", f"stop_conditions={len(out['stop_conditions'])}"]
for qid, r in out["rows"].items():
    lines.append(f"{qid}: {r['verdict']}/{r['kind']} calls={r['calls']} sec={r['seconds']} len={r['answer_len']} slot_parse={r['slot_parse']}")
for parent, p in out["parents"].items():
    lines.append(f"{parent}: base={p['base_verdict']} host_slot_verdict={p['slot_verdict']} calls={p['calls_sum']}/48 seconds={p['seconds_sum']}/300 caps_ok={p['caps_ok']} valid={p['slot_validation'].get('valid')} filled={p['slot_validation'].get('filled')} unfilled={len(p['unfilled'])} errors={p['slot_errors'][:3]} scope={p['host_only_scope']} semantic={p['semantic_verdict']}")
(EV / "dev-analysis.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
