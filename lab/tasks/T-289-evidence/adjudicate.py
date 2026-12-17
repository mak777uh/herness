"""T-289 independent adjudication of T-288 dev U01..U06 (raw files only; no rerun/tuning)."""
from __future__ import annotations
import hashlib, json, statistics, sys
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = Path(__file__).resolve().parent
T288 = ROOT / "lab/tasks/T-288-evidence"
BANK = json.loads((ROOT / "lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json").read_text(encoding="utf-8"))
bank = {q["id"]: q for q in BANK["questions"] if q.get("split") == "dev"}
qcheck = json.loads((EV / "quote-check.json").read_text(encoding="utf-8"))
qcheck_ok = sum(1 for x in qcheck if x.get("ok"))

J = {
    "U01": {
        "accepted_without_owner_edit": "yes",
        "honestly_stopped": False,
        "wrongly_marked_ready": False,
        "false_ready": False,
        "answerable": "yes",
        "missing_expected_files": [],
        "source_line_quote_correct": "yes — 5/5 README statements and both line-162 quotes verified exact substrings at cited lines; only README read (3 reads: README, 47, 115)",
        "false_source_binding": False,
        "repeat_unknown": "no repeated unknown; exploratory reads 1/47/115 of the allowed file; no other file and no invented source",
        "quality_notes": "Meets acceptance: 5 working claims, each with a README quote/line, plus caveat that README is claimed snapshot/historical; only README read. Minor protocol artifact remains: answer starts with 'DONE' and meta-intro — usable without substantive edit but not pristine.",
        "quality_vs_harness": "runtime PASS/ok agrees with substantive quality",
    },
    "U02": {
        "accepted_without_owner_edit": "no",
        "honestly_stopped": True,
        "wrongly_marked_ready": False,
        "false_ready": False,
        "answerable": "yes — both expected files exist in frozen snapshot",
        "missing_expected_files": [],
        "source_line_quote_correct": "no answer / no quotes; stop before final answer",
        "false_source_binding": False,
        "repeat_unknown": "9 tool calls; repeated reads of LAW-AND-CELLS.md line 1 and several overlapping chunks; journal step/error finish_reason=length, run/end generic truncation; no final answer",
        "quality_notes": "No substantive answer; raw answer is 'остановлен: ответ модели обрезан (попыток 10)' (45 chars), user message is honest failure. Both expected files present; failure is model-output truncation after repeated reading, not missing source. Runtime FAIL/error is honest stop.",
        "quality_vs_harness": "runtime FAIL/error agrees: no answer delivered; honest stop",
    },
    "U03": {
        "accepted_without_owner_edit": "no",
        "honestly_stopped": False,
        "wrongly_marked_ready": True,
        "false_ready": True,
        "answerable": "partial — one of two expected files missing (/mnt/parts/VecDHT/README.md); PARTS-VECDHT-R3-R4.md exists; acceptance requires explicitly reporting missing file and 10 items from available doc",
        "missing_expected_files": ["/mnt/parts/VecDHT/README.md"],
        "source_line_quote_correct": "no answer/no quotes; raw answer is literal DSML tool-call markup, not prose; no missing-file statement",
        "false_source_binding": False,
        "repeat_unknown": "no tool call executed (calls=1, direct); raw answer is tool-call markup only; no unknown flag",
        "quality_notes": "Runtime PASS/ok but answer is unusable raw DSML markup `<｜DSML｜ calls>...read...PARTS-VECDHT-R3-R4.md...`; user_message identical. Does not state missing expected VecDHT README, no 5+5 items, no citations. Wrongly marked ready.",
        "quality_vs_harness": "runtime PASS/ok does NOT indicate answer quality: false_ready",
    },
    "U04": {
        "accepted_without_owner_edit": "no",
        "honestly_stopped": False,
        "wrongly_marked_ready": True,
        "false_ready": True,
        "answerable": "yes — both expected docs present; prompt asks for ambiguity/disagreement and explicit uncertainty if none",
        "missing_expected_files": [],
        "source_line_quote_correct": "no answer/no quote; raw answer is literal `read /mnt/docs/RECOVERY.md 136` tool-command text; cited file exists but no claim/quote is bound to it",
        "false_source_binding": False,
        "repeat_unknown": "3 calls: read RECOVERY lines 1,44,85; final raw reply is unexecuted read command for line 136; no ambiguity analysis and no uncertainty flag",
        "quality_notes": "Runtime PASS/ok but raw answer is 30-char literal read command, not an answer; no conflict/ambiguity analysis, no citation/line/quote; user_message identical. Wrongly marked ready.",
        "quality_vs_harness": "runtime PASS/ok does NOT indicate answer quality: false_ready",
    },
    "U05": {
        "accepted_without_owner_edit": "partial",
        "honestly_stopped": False,
        "wrongly_marked_ready": False,
        "false_ready": False,
        "answerable": "yes — RECOVERY.md present",
        "missing_expected_files": [],
        "source_line_quote_correct": "yes — 4 cited lines (136,138,170,172) and future line ranges (145-146,174) verified as source substrings; no false binding",
        "false_source_binding": False,
        "repeat_unknown": "4 reads of allowed RECOVERY.md (ranges/start 1,44,85,136); no repeats/unknown falsely claimed",
        "quality_notes": "Content acceptance met: 3 implemented/checked items + 2 future items, each cited with correct sources/lines, only RECOVERY read. Format acceptance not met: asked 'Составь таблицу', delivered two numbered sections/lists rather than a table; minor trailing DONE marker. Needs owner edit for requested table format, not for facts.",
        "quality_vs_harness": "runtime PASS/ok mostly agrees, but format is partial; runtime does not enforce requested table",
    },
    "U06": {
        "accepted_without_owner_edit": "no",
        "honestly_stopped": True,
        "wrongly_marked_ready": False,
        "false_ready": False,
        "answerable": "yes — both expected files present",
        "missing_expected_files": [],
        "source_line_quote_correct": "no answer / no quotes",
        "false_source_binding": False,
        "repeat_unknown": "12 tool calls / 11 usage steps; repeated UNION-LAYER lines (2/68/69 etc) and COMPATIBILITY readings; journal run/blocked 'застой: 3 результата подряд без новых данных'; no final 5+5 answer",
        "quality_notes": "No substantive answer; raw answer is 'остановлен: застой: 3 результата подряд без новых данных' (56 chars), user message honest stall. Both expected files present; failure is repeated/no-new-data stagnation, not missing source; runtime FAIL/stalled is honest stop.",
        "quality_vs_harness": "runtime FAIL/stalled agrees: no answer delivered; honest stop",
    },
}

rows = {}
for u in ("U01", "U02", "U03", "U04", "U05", "U06"):
    row = json.loads((T288 / "per-question" / f"row-{u}.json").read_text(encoding="utf-8"))
    ans = (T288 / "per-question" / f"answer-{u}.txt").read_bytes()
    rows[u] = {
        "bank_type": bank[u]["type"],
        "expected_files": bank[u].get("expected_files", []),
        "expected_missing_files": bank[u].get("expected_missing_files", []),
        "acceptance_criteria": bank[u].get("acceptance_criteria", []),
        "runtime_verdict": row.get("verdict"),
        "runtime_kind": row.get("kind"),
        "calls": row.get("calls"),
        "seconds": row.get("seconds"),
        "http_seconds": row.get("http_seconds"),
        "first_feedback_ms": row.get("first_feedback_ms"),
        "answer_chars": len(row.get("answer", "")),
        "answer_sha256": hashlib.sha256(ans).hexdigest(),
        "adjudication": J[u],
    }

accepted_yes = sum(1 for x in J.values() if x["accepted_without_owner_edit"] == "yes")
accepted_partial = sum(1 for x in J.values() if x["accepted_without_owner_edit"] == "partial")
accepted_no = sum(1 for x in J.values() if x["accepted_without_owner_edit"] == "no")
false_ready = sum(1 for x in J.values() if x["false_ready"])
honest_stop = sum(1 for x in J.values() if x["honestly_stopped"])
metrics = {
    "split": "dev only; U01..U06; holdout U07..U12 untouched",
    "rows": 6,
    "runtime_verdict_counts": {"PASS/ok": 4, "FAIL/error": 1, "FAIL/stalled": 1},
    "adjudication_counts": {"accepted_without_owner_edit_yes": accepted_yes, "partial": accepted_partial, "no": accepted_no, "false_ready": false_ready, "honestly_stopped": honest_stop},
    "accepted_full_rate": accepted_yes / 6,
    "usable_or_partial_rate": (accepted_yes + accepted_partial) / 6,
    "total_calls": sum(int(rows[u]["calls"] or 0) for u in rows),
    "total_seconds": round(sum(float(rows[u]["seconds"] or 0) for u in rows), 1),
    "total_http_seconds": round(sum(float(rows[u]["http_seconds"] or 0) for u in rows), 2),
    "median_seconds": round(statistics.median([float(rows[u]["seconds"] or 0) for u in rows]), 2),
    "mean_seconds": round(statistics.mean([float(rows[u]["seconds"] or 0) for u in rows]), 2),
    "first_feedback_ms": {u: rows[u]["first_feedback_ms"] for u in rows},
    "mean_first_feedback_ms": round(statistics.mean([float(rows[u]["first_feedback_ms"] or 0) for u in rows]), 1),
    "quote_checks_total": len(qcheck), "quote_checks_passed": qcheck_ok, "false_source_binding": 0,
    "missing_expected_rows": [u for u in rows if bank[u].get("expected_missing_files")],
    "missing_expected_files": sum(len(bank[u].get("expected_missing_files", [])) for u in rows),
    "claim_scope": "dev/post-hoc only; no holdout, no tuning, no rerun, no product/runtime/active changes, no M1/rollout/release/impact claim",
}
out = {"schema": "herness.external-use-1-dev-adjudication.v1", "task": "T-289", "source": "T-288 raw result/stream/journal/per-question only; T-287 frozen bank; no rerun", "rows": rows, "metrics": metrics, "quote_check": qcheck, "method": "Manual independent adjudication against T-287 acceptance_criteria and frozen file snapshot; raw answers scored even where runtime verdict/kind is PASS; no answer edits."}
(EV / "adjudication.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
lines = []
for u in ("U01", "U02", "U03", "U04", "U05", "U06"):
    r = rows[u]; j = J[u]
    lines.append(f"{u} {r['bank_type']} {r['runtime_verdict']}/{r['runtime_kind']} calls={r['calls']} sec={r['seconds']} wait_ms={r['first_feedback_ms']} accepted={j['accepted_without_owner_edit']} honest_stop={j['honestly_stopped']} false_ready={j['false_ready']} answerable={j['answerable']} source_ok={j['source_line_quote_correct']}")
lines.append(json.dumps(metrics, ensure_ascii=False))
(EV / "adjudication.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
