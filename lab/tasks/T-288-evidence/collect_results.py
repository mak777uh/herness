#!/usr/bin/env python3
"""T-288: read-only post-processing of the single dev batch; never reruns asks."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-288-evidence"
BANK = ROOT / "lab" / "reports" / "EXTERNAL-USE-1-HISTORY-BANK.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


bank = json.loads(BANK.read_text(encoding="utf-8"))
dev = [q for q in bank["questions"] if q["split"] == "dev"]
by_id = {q["id"]: q for q in dev}
raw_root = EV / "raw-dev"
result_files = sorted(raw_root.glob("*/result.json"), key=lambda p: p.stat().st_mtime, reverse=True)
if not result_files:
    raise SystemExit("NO_RESULT_JSON")
result_path = result_files[0]
run_dir = result_path.parent
result = json.loads(result_path.read_text(encoding="utf-8-sig"))
rows = result.get("rows") or []
out_dir = EV / "per-question"
out_dir.mkdir(exist_ok=True)

seen: list[str] = []
summary_rows = []
manifest_files = {}
for idx, row in enumerate(rows, 1):
    qid = row.get("question_id")
    q = by_id.get(qid)
    if q is None:
        qid = f"UNKNOWN-{idx}"
    seen.append(qid)
    answer = str(row.get("answer") or "")
    user_message = str(row.get("user_message") or "")
    (out_dir / f"answer-{qid}.txt").write_text(answer, encoding="utf-8")
    (out_dir / f"user-message-{qid}.txt").write_text(user_message, encoding="utf-8")
    (out_dir / f"row-{qid}.json").write_text(
        json.dumps(row, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / f"telemetry-{qid}.json").write_text(
        json.dumps(row.get("telemetry"), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    stream_src = run_dir / f"stream-{idx}.jsonl"
    journal_src = run_dir / f"journal-{idx}.bin"
    if stream_src.exists():
        shutil.copyfile(stream_src, out_dir / f"stream-{qid}.jsonl")
    if journal_src.exists():
        shutil.copyfile(journal_src, out_dir / f"journal-{qid}.bin")
    # raw stream from final file cannot be split per ask safely; per-index already copied by runner.
    rec = {
        "question_id": qid,
        "type": q["type"] if q else None,
        "provenance": q["provenance"] if q else None,
        "expected_files": q["expected_files"] if q else None,
        "expected_missing_files": q.get("expected_missing_files", []) if q else None,
        "prompt_sha256": hashlib.sha256(str(q["text"]).encode("utf-8")).hexdigest() if q else None,
        "prompt_exact_match": bool(q and row.get("task") == q["text"]),
        "verdict": row.get("verdict"),
        "kind": row.get("kind"),
        "seconds": row.get("seconds"),
        "http_seconds": row.get("http_seconds"),
        "calls": row.get("calls"),
        "answer_chars": len(answer),
        "user_message_chars": len(user_message),
        "diagnostic": row.get("diagnostic"),
        "delivery_failed": row.get("delivery_failed"),
        "first_feedback_ms": row.get("first_feedback_ms"),
        "telemetry": row.get("telemetry"),
        "usage": row.get("usage"),
        "reason": row.get("reason"),
        "evidence": row.get("evidence"),
        "stream_file": f"per-question/stream-{qid}.jsonl" if stream_src.exists() else None,
        "journal_file": f"per-question/journal-{qid}.bin" if journal_src.exists() else None,
        "answer_file": f"per-question/answer-{qid}.txt",
        "row_file": f"per-question/row-{qid}.json",
    }
    summary_rows.append(rec)

for p in sorted([*out_dir.iterdir(), *run_dir.iterdir()]):
    if p.is_file():
        manifest_files[str(p.relative_to(EV)).replace("\\", "/")] = {"sha256": sha(p), "bytes": p.stat().st_size}

summary = {
    "task": "T-288 EXTERNAL-USE-1 dev batch — raw results preserved, evaluation/adjudication separate",
    "status": "batch_completed_rows_preserved" if len(rows) == 6 else f"PARTIAL_ROWS_{len(rows)}_STOP_NO_RERUN",
    "stamp": result.get("stamp"),
    "run_dir": str(run_dir),
    "root": result.get("root"),
    "port": result.get("port"),
    "warm_port": result.get("warm_port"),
    "expected_ids": ["U01", "U02", "U03", "U04", "U05", "U06"],
    "seen_ids": seen,
    "rows_count": len(rows),
    "all_prompt_exact": all(r["prompt_exact_match"] for r in summary_rows),
    "rows": summary_rows,
    "source_hashes": {
        "bank": sha(BANK),
        "questions_dev": sha(EV / "questions-dev.json"),
        "sources_snapshot": sha(EV / "sources-snapshot.json"),
    },
    "run_console": "e2e-console.txt",
    "raw_result": str(result_path.relative_to(EV)).replace("\\", "/"),
    "manifest": "manifest.json",
    "no_rerun": "This script only reads existing raw files. It does not call /ask or rerun anything.",
    "evaluation": "No acceptance/impact verdict here; raw rows are for separate evaluation.",
}
(EV / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
manifest = {
    "task": "T-288",
    "run_dir": str(run_dir),
    "files": manifest_files,
}
(EV / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({
    "status": summary["status"], "run_dir": summary["run_dir"],
    "rows": [
        {k: r[k] for k in ("question_id", "verdict", "kind", "seconds", "calls",
                           "answer_chars", "prompt_exact_match", "diagnostic", "delivery_failed")}
        for r in summary_rows
    ],
    "files_manifested": len(manifest_files),
}, ensure_ascii=False, indent=2))
