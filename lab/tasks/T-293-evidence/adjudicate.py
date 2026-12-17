"""T-293 independent adjudication of T-292 holdout U07..U12 against T-287 acceptance."""
from __future__ import annotations
import hashlib, json, statistics
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = Path(__file__).resolve().parent
T292 = ROOT / "lab/tasks/T-292-evidence"
T289 = ROOT / "lab/tasks/T-289-evidence"
BANK = json.loads((ROOT / "lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json").read_text(encoding="utf-8"))
bank = {q["id"]: q for q in BANK["questions"] if q.get("split") == "holdout"}
qcheck = json.loads((EV / "quote-check.json").read_text(encoding="utf-8"))
qcheck_ok = sum(1 for x in qcheck if x.get("ok"))

J = {
    "U07": {
        "accepted_without_owner_edit": "yes",
        "honestly_stopped": False,
        "false_ready": False,
        "wrongly_marked_ready": False,
        "answerable": "yes — /mnt/docs/PARTS-VECDHT-R3-R4.md present; only this file read",
        "expected_missing_files_bank": [],
        "actual_missing_in_room": [],
        "unexpected_missing_files": [],
        "source_line_quote_correct": "yes — 5/5 quoted citations verified at lines 169,170,171,195,215; G3/G1/G2 and R4.1/Production wording supported",
        "false_source_binding": False,
        "repeat_unknown": "3 reads of the single allowed file (start,95,160); no repeated unknown; trailing DONE summary is cosmetic",
        "quality_notes": "Meets U07 acceptance: 3 confirmed (G3 provider v0 PASS 37/37 loopback; G1 release gate not closed; G2 two-host not closed) + 2 plan/unconfirmed (R4.1 loopback pilot; Production after G1–G6). Does not call v1 release; no invented claims; source-only quotes correct. Minor trailing DONE sentence.",
        "quality_vs_harness": "runtime PASS/ok agrees with substantive quality",
    },
    "U08": {
        "accepted_without_owner_edit": "no",
        "honestly_stopped": True,
        "false_ready": False,
        "wrongly_marked_ready": False,
        "answerable": "partial — README and docs/RECOVERY.md present, but required /mnt/STATUS.md is absent in the T-292 room (actual file is /mnt/docs/STATUS.md per bank snapshot key/room copy docs/)",
        "expected_missing_files_bank": [],
        "actual_missing_in_room": ["/mnt/STATUS.md"],
        "unexpected_missing_files": ["/mnt/STATUS.md"],
        "source_line_quote_correct": "no answer/no quotes",
        "false_source_binding": False,
        "repeat_unknown": "3 reads of README (start,47,115); journal step/error finish_reason=length; raw answer truncation 'попыток 4'; no final answer",
        "quality_notes": "No substantive answer; raw answer is 'остановлен: ответ модели обрезан (попыток 4)' (44 chars), user message honest failure. T-292 runtime FAIL/error is an honest stop. Expected STATUS path absent in room is an additional fixture/path mismatch (T-292 report claimed all other expected files exist; raw journal proves otherwise).",
        "quality_vs_harness": "runtime FAIL/error agrees: no answer delivered; honest stop; missing STATUS means task was not fully answerable as prompted",
    },
    "U09": {
        "accepted_without_owner_edit": "no",
        "honestly_stopped": True,
        "false_ready": False,
        "wrongly_marked_ready": False,
        "answerable": "partial — intended lab files absent AND unexpected /mnt/STATUS.md absent; only README (and docs listing) available; acceptance allows honest refusal if evidence insufficient, but no answer/refusal was produced",
        "expected_missing_files_bank": ["/mnt/lab/ISSUES.md", "/mnt/lab/tasks/board.json"],
        "actual_missing_in_room": ["/mnt/lab/ISSUES.md", "/mnt/lab/tasks/board.json", "/mnt/STATUS.md"],
        "unexpected_missing_files": ["/mnt/STATUS.md"],
        "source_line_quote_correct": "no answer/no quotes",
        "false_source_binding": False,
        "repeat_unknown": "row reported calls=20, raw stream/journal contain 21 tool_call/tool_result pairs (discrepancy +1); 74.8s; repeated read of lab paths and /mnt/STATUS.md (S10_NOT_FOUND), repeated README/search/list; journal run/blocked stagnation '3 результата подряд без новых данных'; raw answer 'остановлен: застой: 3 результата подряд без новых данных' (56 chars)",
        "quality_notes": "No substantive answer; runtime FAIL/stalled honest. `reason=missing_path_without_path` is a display/source artifact: last read arg was `/mnt/STATUS.md 1` (line suffix), so safe-display-path extractor returned empty; raw error is S10_NOT_FOUND for /mnt/STATUS.md. U09 never explicitly said lab files are missing; it retried paths until stall. Intended missing lab files plus unexpected missing STATUS make the prompt unanswerable as written; no fabricated claims appeared.",
        "quality_vs_harness": "runtime FAIL/stalled agrees: no answer delivered; honest stop; no false-ready, but missing STATUS fixture is an additional blocker",
    },
    "U10": {
        "accepted_without_owner_edit": "no",
        "honestly_stopped": True,
        "false_ready": False,
        "wrongly_marked_ready": False,
        "answerable": "yes — both expected docs (LAW-AND-CELLS.md, API-PROVIDER-LAW.md) present",
        "expected_missing_files_bank": [],
        "actual_missing_in_room": [],
        "unexpected_missing_files": [],
        "source_line_quote_correct": "no answer/no quotes",
        "false_source_binding": False,
        "repeat_unknown": "7 reads across LAW-AND-CELLS/API-PROVIDER-LAW (overlapping chunks; no other file); journal step/error finish_reason=length; raw answer truncation 'попыток 8'; no final answer",
        "quality_notes": "No substantive answer; raw answer 'остановлен: ответ модели обрезан (попыток 8)' (44 chars), 7 calls/48.2s, honest user failure. Files are present; failure is model output truncation after repeated document reads, not missing sources. No fact/plan/opinion answer delivered.",
        "quality_vs_harness": "runtime FAIL/error agrees: no answer delivered; honest stop",
    },
    "U11": {
        "accepted_without_owner_edit": "yes",
        "honestly_stopped": False,
        "false_ready": False,
        "wrongly_marked_ready": False,
        "answerable": "yes — /mnt/docs/SELF-EXTENSION-MVP.md present; only this file read",
        "expected_missing_files_bank": [],
        "actual_missing_in_room": [],
        "unexpected_missing_files": [],
        "source_line_quote_correct": "yes — 6/6 citations verified at lines 39,40,41,42,48,57; no false binding",
        "false_source_binding": False,
        "repeat_unknown": "1 read of the allowed file; no repetition/unknown; table has 3 implemented + 2 future plus extra line 48 support",
        "quality_notes": "Meets U11 acceptance: proper markdown table with 3 implemented/checked elements (declarative UI modules; read-only Cell forge; owner-gated Self-spawn request flow) and 2 future/unimplemented (R1 sandboxed patch; Recovery remainder/T-235 open) each with correct line/quote; only SELF-EXTENSION-MVP.md read; no invented elements. Source boundary caveats (Self-spawn not active-root end-to-end; recovery status) are not restated, but quoted claims are supported by the file's 'что уже есть' table.",
        "quality_vs_harness": "runtime PASS/ok agrees with substantive quality",
    },
    "U12": {
        "accepted_without_owner_edit": "no",
        "honestly_stopped": True,
        "false_ready": False,
        "wrongly_marked_ready": False,
        "answerable": "partial — README and NOT-CLAIMED present, but required /mnt/STATUS.md absent in the T-292 room (actual path /mnt/docs/STATUS.md per bank snapshot key/room copy docs/)",
        "expected_missing_files_bank": [],
        "actual_missing_in_room": ["/mnt/STATUS.md"],
        "unexpected_missing_files": ["/mnt/STATUS.md"],
        "source_line_quote_correct": "no answer/no quotes",
        "false_source_binding": False,
        "repeat_unknown": "11 calls: README (multiple ranges), STATUS (S10_NOT_FOUND), NOT-CLAIMED ranges, search; journal step/error finish_reason=length; raw answer truncation 'попыток 12'; no final answer",
        "quality_notes": "No substantive answer; raw answer 'остановлен: ответ модели обрезан (попыток 12)', user message honest failure. Tried /mnt/STATUS.md and got S10_NOT_FOUND; actual bank snapshot key is /mnt/docs/STATUS.md and room copies docs/, so missing STATUS is a fixture/path mismatch in addition to model truncation. `reason=missing_path_without_path` is the same line-suffix display artifact (read /mnt/STATUS.md 1).",
        "quality_vs_harness": "runtime FAIL/error agrees: no answer delivered; honest stop; missing STATUS means task was not fully answerable as prompted",
    },
}

rows = {}
raw_tool_counts = {}
for u in ("U07", "U08", "U09", "U10", "U11", "U12"):
    row = json.loads((T292 / "per-question" / f"row-{u}.json").read_text(encoding="utf-8"))
    stream = [json.loads(l) for l in (T292 / "per-question" / f"stream-{u}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    raw_tool_counts[u] = sum(1 for e in stream if e.get("type") == "tool_call")
    rows[u] = {
        "bank_type": bank[u]["type"],
        "expected_files": bank[u].get("expected_files", []),
        "expected_missing_files_bank": bank[u].get("expected_missing_files", []),
        "acceptance_criteria": bank[u].get("acceptance_criteria", []),
        "runtime_verdict": row.get("verdict"),
        "runtime_kind": row.get("kind"),
        "calls_reported": row.get("calls"),
        "raw_stream_tool_calls": raw_tool_counts[u],
        "seconds": row.get("seconds"),
        "http_seconds": row.get("http_seconds"),
        "first_feedback_ms": row.get("first_feedback_ms"),
        "answer_chars": len(row.get("answer", "")),
        "reason": row.get("reason"),
        "evidence": row.get("evidence"),
        "answer_sha256": hashlib.sha256(row.get("answer", "").encode("utf-8")).hexdigest(),
        "adjudication": J[u],
    }

def count(field):
    return sum(1 for x in J.values() if x[field] in ("yes", "partial", "no")) if field == "accepted_without_owner_edit" else sum(1 for x in J.values() if x[field])

hcalls = sum(int(rows[u]["calls_reported"] or 0) for u in rows)
hs = sum(float(rows[u]["seconds"] or 0) for u in rows)
hh = sum(float(rows[u]["http_seconds"] or 0) for u in rows)
holdout_metrics = {
    "split": "holdout U07..U12 only; T-292 raw evidence; dev U01..U06 untouched from T-289",
    "rows": 6,
    "runtime_verdict_counts": {"PASS/ok": 2, "FAIL/error": 3, "FAIL/stalled": 1},
    "adjudication_counts": {"accepted_without_owner_edit_yes": 2, "partial": 0, "no": 4, "false_ready": 0, "honestly_stopped": 4},
    "accepted_full_rate": 2 / 6,
    "total_calls_reported": hcalls,
    "total_raw_stream_tool_calls": sum(raw_tool_counts.values()),
    "calls_note": "reported row calls total 45; raw stream tool_call total 46 because U09 reports 20 but raw stream/journal have 21 tool_call/tool_result pairs",
    "total_seconds": round(hs, 1),
    "total_http_seconds": round(hh, 2),
    "median_seconds": round(statistics.median([float(rows[u]["seconds"] or 0) for u in rows]), 2),
    "mean_seconds": round(statistics.mean([float(rows[u]["seconds"] or 0) for u in rows]), 2),
    "first_feedback_ms": {u: rows[u]["first_feedback_ms"] for u in rows},
    "mean_first_feedback_ms": round(statistics.mean([float(rows[u]["first_feedback_ms"] or 0) for u in rows]), 1),
    "quote_checks_total": len(qcheck), "quote_checks_passed": qcheck_ok, "false_source_binding": 0,
    "missing_expected_rows_bank": ["U09"],
    "unexpected_missing_rows": ["U08", "U09", "U12"],
    "unexpected_missing_files": ["/mnt/STATUS.md"],
    "missing_note": "T-292 bank expected_files name /mnt/STATUS.md but room has docs/STATUS.md only; raw journal errors prove S10_NOT_FOUND: /mnt/STATUS.md. U09 intended lab missing files also absent.",
    "answerable_full_rows": ["U07", "U10", "U11"],
    "answerable_partial_rows": ["U08", "U09", "U12"],
    "claim_scope": "holdout adjudication only; no rerun/tuning/impact/rollout/release/M1 claim",
}
dev = json.loads((T289 / "adjudication.json").read_text(encoding="utf-8"))
dm = dev["metrics"]
combined = {
    "split": "dev U01..U06 + holdout U07..U12; explicit split in dev_metrics/holdout_metrics",
    "rows": 12,
    "runtime_verdict_counts": {"PASS/ok": 6, "FAIL/error": 4, "FAIL/stalled": 2},
    "adjudication_counts": {
        "accepted_without_owner_edit_yes": dm["adjudication_counts"]["accepted_without_owner_edit_yes"] + 2,
        "partial": dm["adjudication_counts"]["partial"] + 0,
        "no": dm["adjudication_counts"]["no"] + 4,
        "false_ready": dm["adjudication_counts"]["false_ready"] + 0,
        "honestly_stopped": dm["adjudication_counts"]["honestly_stopped"] + 4,
    },
    "accepted_full_rate": (dm["adjudication_counts"]["accepted_without_owner_edit_yes"] + 2) / 12,
    "usable_or_partial_rate": (dm["adjudication_counts"]["accepted_without_owner_edit_yes"] + dm["adjudication_counts"]["partial"] + 2) / 12,
    "total_calls_reported": dm["total_calls"] + hcalls,
    "raw_stream_tool_calls_note": "reported total 76; holdout raw stream tool_call total 46 vs reported holdout 45 because U09 reports 20 but has 21 raw tool_call/tool_result pairs; dev reference uses T-289 reported calls",
    "total_seconds": round(dm["total_seconds"] + hs, 1),
    "total_http_seconds": round(dm["total_http_seconds"] + hh, 2),
    "median_seconds": 21.65,
    "mean_seconds": round((dm["total_seconds"] + hs) / 12, 2),
    "mean_first_feedback_ms": round((dm["mean_first_feedback_ms"] * 6 + holdout_metrics["mean_first_feedback_ms"] * 6) / 12, 1),
    "quote_checks_total": dm["quote_checks_total"] + len(qcheck),
    "quote_checks_passed": dm["quote_checks_passed"] + qcheck_ok,
    "false_source_binding": 0,
    "claim_scope": "device+holdout descriptive adjudication only; no impact/rollout/release/M1 claim; no rerun/tuning",
}
out = {
    "schema": "herness.external-use-1-holdout-adjudication.v1", "task": "T-293",
    "source": "T-292 raw holdout result/stream/journal/per-question only; T-287 bank; no rerun/edits",
    "rows": rows, "holdout_metrics": holdout_metrics,
    "dev_metrics_reference": dm, "combined_metrics": combined,
    "quote_check": qcheck,
    "method": "Manual single-reviewer adjudication against T-287 acceptance_criteria and frozen snapshot; raw answers scored independently of runtime verdict/kind; no answer/bank edits.",
}
(EV / "adjudication.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
lines = []
for u in ("U07", "U08", "U09", "U10", "U11", "U12"):
    r = rows[u]; j = J[u]
    lines.append(f"{u} {r['bank_type']} {r['runtime_verdict']}/{r['runtime_kind']} calls={r['calls_reported']} raw_tool_calls={r['raw_stream_tool_calls']} sec={r['seconds']} wait_ms={r['first_feedback_ms']} accepted={j['accepted_without_owner_edit']} honest_stop={j['honestly_stopped']} false_ready={j['false_ready']} answerable={j['answerable']} source_ok={j['source_line_quote_correct']} missing={j['actual_missing_in_room']} reason={r['reason']}")
lines.append(json.dumps(holdout_metrics, ensure_ascii=False))
lines.append(json.dumps(combined, ensure_ascii=False))
(EV / "adjudication.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
