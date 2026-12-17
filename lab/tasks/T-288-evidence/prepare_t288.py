#!/usr/bin/env python3
"""T-288: freeze T-287 dev half, snapshot docs and pre-register the temp-only run."""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
BANK = ROOT / "lab" / "reports" / "EXTERNAL-USE-1-HISTORY-BANK.json"
HISTORY = ROOT / "intake" / "history.jsonl"
EVIDENCE = ROOT / "lab" / "tasks" / "T-288-evidence"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def head() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


bank_bytes = BANK.read_bytes()
bank = json.loads(bank_bytes)
questions = bank["questions"]
dev = [q for q in questions if q["split"] == "dev"]
holdout = [q for q in questions if q["split"] == "holdout"]
assert [q["id"] for q in dev] == ["U01", "U02", "U03", "U04", "U05", "U06"]
assert len(holdout) == 6 and {q["split"] for q in questions} == {"dev", "holdout"}
assert len({q["text"] for q in dev}) == 6

evidence_questions = {
    "schema": "e2e-questions-v1",
    "bank": "lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json",
    "task": "T-288",
    "split": "dev",
    "questions": [
        {
            "id": q["id"],
            "suite": "rough",
            "prompt": q["text"],
            "check": {"kind": "manual", "flags": ["no_stall", "nonempty"]},
            "note": (
                f"EXTERNAL-USE-1 dev {q['id']} type={q['type']} provenance={q['provenance']}; "
                f"expected_files={q['expected_files']}; expected_missing={q.get('expected_missing_files', [])}"
            ),
            "expected_files": q["expected_files"],
            "expected_missing_files": q.get("expected_missing_files", []),
            "type": q["type"],
            "provenance": q["provenance"],
        }
        for q in dev
    ],
}
assert all(q["prompt"] == dev[i]["text"] for i, q in enumerate(evidence_questions["questions"]))
assert not any(h["id"] in [q["id"] for q in evidence_questions["questions"]] for h in holdout)
(EVIDENCE / "questions-dev.json").write_text(
    json.dumps(evidence_questions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)

room_manifest = json.loads((ROOT / "lab" / "room.json").read_text(encoding="utf-8"))
copy = room_manifest.get("copy", {})


def room_local(room_path: str) -> str | None:
    if room_path == "/mnt/README.md":
        return "README.md"
    if room_path == "/mnt/NOT-CLAIMED.md":
        return "NOT-CLAIMED.md"
    if room_path == "/mnt/STATUS.md":
        return "docs/STATUS.md"
    if room_path.startswith("/mnt/docs/"):
        return "docs/" + room_path[len("/mnt/docs/"):]
    return None  # parts/ and lab/ are not copied by lab/room.json


all_paths: list[str] = []
for q in dev:
    for p in q["expected_files"]:
        if p not in all_paths:
            all_paths.append(p)

files: dict[str, dict] = {}
bank_snapshot = bank.get("file_snapshots_observed_local", {})
deltas: list[dict] = []
for room_path in all_paths:
    rel = room_local(room_path)
    present = bool(rel and (ROOT / rel).is_file())
    entry = {
        "room_path": room_path,
        "local_path": rel,
        "in_room_copy_manifest": bool(present),
        "room_present_expected": present,
        "expected_missing": room_path in {p for q in dev for p in q.get("expected_missing_files", [])},
        "exists_local": bool(rel and (ROOT / rel).is_file()),
        "sha256": sha256(ROOT / rel) if present else None,
        "bytes": (ROOT / rel).stat().st_size if present else None,
        "bank_recorded_sha256": (bank_snapshot.get(room_path) or {}).get("sha256"),
    }
    # For absent-in-room expected paths record local existence separately
    if not present and rel:
        entry["local_exists_but_not_copied_to_room"] = (ROOT / rel).is_file()
    files[room_path] = entry
    if entry["bank_recorded_sha256"] and entry["sha256"] and entry["bank_recorded_sha256"] != entry["sha256"]:
        deltas.append({
            "room_path": room_path,
            "bank_recorded_sha256": entry["bank_recorded_sha256"],
            "frozen_sha256": entry["sha256"],
            "reason": "docs/RECOVERY.md gained T-286 section 11 (commit ac4bdfe3) after T-287 bank was built; current HEAD snapshot is frozen for T-288",
        })

snapshot = {
    "schema": "herness.external-use-1.t288.sources-snapshot.v1",
    "task": "T-288",
    "split": "dev",
    "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
    "git_head": head(),
    "bank_path": "lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json",
    "bank_sha256": sha256(BANK),
    "history_path": "intake/history.jsonl",
    "history_sha256": sha256(HISTORY),
    "room_manifest_sha256": sha256(ROOT / "lab" / "room.json"),
    "room_manifest_note": "lab/room.json copies README.md, NOT-CLAIMED.md, docs/, failures, runs/dump, history/gitlog.txt; lab/ and parts/ are not copied into the room",
    "files": files,
    "per_question": {
        q["id"]: {
            "type": q["type"], "provenance": q["provenance"],
            "expected_files": q["expected_files"],
            "expected_missing_files": q.get("expected_missing_files", []),
            "prompt_sha256": hashlib.sha256(q["text"].encode("utf-8")).hexdigest(),
            "source": q["source"],
        }
        for q in dev
    },
    "deltas_vs_t287_bank_observed_local": deltas,
}
snapshot_canon = json.dumps(
    {"files": files, "per_question": snapshot["per_question"]},
    ensure_ascii=False, sort_keys=True,
).encode("utf-8")
snapshot["frozen_snapshot_sha256"] = hashlib.sha256(snapshot_canon).hexdigest()
(EVIDENCE / "sources-snapshot.json").write_text(
    json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)

plan = {
    "schema": "herness.external-use-1.t288.run-plan.v1",
    "task": "T-288",
    "status": "preregistered_not_yet_run",
    "created_at_utc": datetime.now(timezone.utc).isoformat(),
    "owner_authorization": "Owner direct 17.12: use real history questions and turn into tasks; T-288 dev batch authorized by lead",
    "scope": "ONLY dev half U01..U06 (EXTERNAL-USE-1-D01..D06) from T-287 bank; holdout U07..U12 never selected/read as prompts",
    "questions": [
        {"id": q["id"], "type": q["type"], "provenance": q["provenance"],
         "prompt_sha256": hashlib.sha256(q["text"].encode("utf-8")).hexdigest(),
         "expected_files": q["expected_files"], "expected_missing_files": q.get("expected_missing_files", [])}
        for q in dev
    ],
    "order": [q["id"] for q in dev],
    "runner": {
        "script": "C:/111/herness-lab/e2e-headless.ps1",
        "command": "e2e-headless.ps1 -QuestionsPath C:/111/herness/lab/tasks/T-288-evidence/questions-dev.json -Suite rough -OutDir C:/111/herness/lab/tasks/T-288-evidence/raw-dev -TimeoutSec 420",
        "temp_ports": [8792, 8797],
        "single_flight_lock": "C:/111/herness-lab/ops/harness.lock",
        "temp_root_pattern": "C:/111/herness-lab/temp-e2e-<stamp>",
        "active_root_never_used": True,
        "batch": "one invocation, six asks sequentially, no retries/reruns",
    },
    "budget": {"max_steps_per_question": 24, "timeout_s_per_question": 420, "asks": 6},
    "tools": {"allowed": ["list", "read", "search"], "forbidden": ["write", "shell"], "room_ui_criteria": "max_steps=24, max_allowance=0.1, must_not_call=['write'], tools=['search','list','read']"},
    "frozen_snapshot_sha256": snapshot["frozen_snapshot_sha256"],
    "snapshot_deltas": deltas,
    "preserve": {
        "outdir": "lab/tasks/T-288-evidence/raw-dev",
        "per_question": ["raw result row (answer, verdict, kind, seconds, calls, metrics, telemetry)", "stream-<idx>.jsonl", "journal-<idx>.bin", "task-<idx>-* logs", "telemetry.jsonl", "answer-UXX.txt and telemetry-UXX.json extracted read-only after run"],
        "run_files": ["room_ui.out.txt", "room_ui.err.txt", "result.json", "telemetry.jsonl", "stream.jsonl", "user-message.json"],
        "no_rerun": "If any row fails/truncates/unknown or runner aborts, preserve rows and stop; do not retry or rerun.",
    },
    "preconditions_required": [
        "lock absent, temp ports 8792/8797 free, only active 8791/GUI 31092 untouched",
        "python bin/active_guard.py --root C:/111/herness returns rc0",
        "T-287 bank hash 50f7f4c43480a285c3124091cbdb01d5ea74ffd02e13308e0596ff689caff577; history hash e5c10f3714b3ed5c67ad612597262f5a10722868fd4bd89a4f82c7df23ee450e",
        "frozen docs snapshot recorded; bank snapshot delta only RECOVERY.md (T-286 §11), current HEAD snapshot used for all six",
        "no other temp runner/lock; e2e-headless.ps1 syntax parse ok; questions-dev.json has exactly six dev prompts and no holdout",
    ],
    "stop_conditions": [
        "lock present / temp port occupied / active guard blocked / snapshot or bank hash mismatch / runner aborts",
        "then do not rerun; save preconditions/partial logs, report honest stop",
    ],
    "evaluation": "SEPARATE; no adjudication/acceptance/impact claim in T-288; preserve raw rows for independent evaluation; no holdout tuning",
    "limits": ["live dev asks on temp stand only; not held-out/rollout/M1", "no prompt/default/sealed/accept/loopmod/gates/active changes"],
}
(EVIDENCE / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

md = [
    "# T-288 — EXTERNAL-USE-1 dev batch plan (pre-registered)",
    "",
    f"- Created: {plan['created_at_utc']}",
    f"- Frozen snapshot sha256: `{snapshot['frozen_snapshot_sha256']}`",
    f"- Bank sha256: `{snapshot['bank_sha256']}`; history sha256: `{snapshot['history_sha256']}`; HEAD: `{snapshot['git_head']}`",
    "- Scope: **only dev U01..U06** (EXTERNAL-USE-1-D01..D06); holdout U07..U12 not selected; no tuning.",
    "- Order: U01, U02, U03, U04, U05, U06 — one invocation, exactly six `/ask`, no retries/reruns.",
    "- Temp stand: room_ui **8792**, warm **8797**, single-flight lock `C:/111/herness-lab/ops/harness.lock`, temp root `temp-e2e-<stamp>`. Active 8791/GUI 31092 untouched.",
    "- Budget: max_steps 24 / timeout 420s per question; tools allowed list/read/search, write forbidden; shell not in tool set.",
    "- Frozen docs: see `sources-snapshot.json`. Bank observed snapshot delta: `/mnt/docs/RECOVERY.md` changed by T-286 §11 after T-287; current HEAD `ac4bdfe3` snapshot is frozen for all six tasks.",
    "- Preserve: raw result, per-question streams/journals/logs, telemetry, raw answers; no retries if failed/truncated — stop and report honestly.",
    "- Evaluation/adjudication: **separate**; no acceptance/impact claim in T-288.",
    "",
    "| id | type | provenance | expected files | missing expected |",
    "|---|---|---|---|---|",
]
for q in dev:
    md.append(f"| {q['id']} | {q['type']} | {q['provenance']} | {', '.join(q['expected_files'])} | {', '.join(q.get('expected_missing_files', [])) or '—'} |")
md += ["", "## Preconditions", ""] + [f"- {p}" for p in plan["preconditions_required"]]
md += ["", "## Stop conditions", ""] + [f"- {p}" for p in plan["stop_conditions"]]
(EVIDENCE / "plan.md").write_text("\n".join(md) + "\n", encoding="utf-8")

print(json.dumps({
    "dev_ids": [q["id"] for q in dev],
    "bank_sha256": snapshot["bank_sha256"],
    "history_sha256": snapshot["history_sha256"],
    "frozen_snapshot_sha256": snapshot["frozen_snapshot_sha256"],
    "snapshot_files": len(files),
    "deltas": deltas,
    "questions_path": str(EVIDENCE / "questions-dev.json"),
}, ensure_ascii=False, indent=2))
