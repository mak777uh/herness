#!/usr/bin/env python3
"""T-292: freeze holdout U07..U12 from T-287 bank and pre-register temp-only run."""
from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r"C:\111\herness")
BANK = ROOT / "lab" / "reports" / "EXTERNAL-USE-1-HISTORY-BANK.json"
HISTORY = ROOT / "intake" / "history.jsonl"
EV = ROOT / "lab" / "tasks" / "T-292-evidence"
T288_SNAP = ROOT / "lab" / "tasks" / "T-288-evidence" / "sources-snapshot.json"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def head() -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


bank_bytes = BANK.read_bytes()
bank = json.loads(bank_bytes)
questions = bank["questions"]
holdout = [q for q in questions if q["split"] == "holdout"]
dev = [q for q in questions if q["split"] == "dev"]
assert [q["id"] for q in holdout] == ["U07", "U08", "U09", "U10", "U11", "U12"]
assert [q["id"] for q in dev] == ["U01", "U02", "U03", "U04", "U05", "U06"]
t288 = json.loads(T288_SNAP.read_text(encoding="utf-8"))

qdoc = {
    "schema": "e2e-questions-v1",
    "bank": "lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json",
    "task": "T-292",
    "split": "holdout",
    "questions": [
        {
            "id": q["id"],
            "suite": "rough",
            "prompt": q["text"],
            "check": {"kind": "manual", "flags": ["no_stall", "nonempty"]},
            "note": (
                f"EXTERNAL-USE-1 holdout {q['id']} type={q['type']} provenance={q['provenance']}; "
                f"expected_files={q['expected_files']}; expected_missing={q.get('expected_missing_files', [])}"
            ),
            "expected_files": q["expected_files"],
            "expected_missing_files": q.get("expected_missing_files", []),
            "type": q["type"],
            "provenance": q["provenance"],
        }
        for q in holdout
    ],
}
assert all(q["prompt"] == holdout[i]["text"] for i, q in enumerate(qdoc["questions"]))
assert not any(d["id"] in [q["id"] for q in qdoc["questions"]] for d in dev)
assert not any(d["text"] in [q["prompt"] for q in qdoc["questions"]] for d in dev)
(EV / "questions-holdout.json").write_text(json.dumps(qdoc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

room_manifest = json.loads((ROOT / "lab" / "room.json").read_text(encoding="utf-8"))


def room_local(room_path: str) -> str | None:
    if room_path == "/mnt/README.md":
        return "README.md"
    if room_path == "/mnt/NOT-CLAIMED.md":
        return "NOT-CLAIMED.md"
    if room_path == "/mnt/STATUS.md":
        return "docs/STATUS.md"
    if room_path.startswith("/mnt/docs/"):
        return "docs/" + room_path[len("/mnt/docs/"):]
    return None  # lab/ and parts/ not copied into room


paths: list[str] = []
for q in holdout:
    for p in q["expected_files"]:
        if p not in paths:
            paths.append(p)

bank_snapshot = bank.get("file_snapshots_observed_local", {})
files: dict[str, dict] = {}
deltas: list[dict] = []
for p in paths:
    rel = room_local(p)
    present = bool(rel and (ROOT / rel).is_file())
    cur = sha(ROOT / rel) if present else None
    t288_entry = t288.get("files", {}).get(p)
    bank_key = p if p in bank_snapshot else ("/mnt/" + rel.replace("\\", "/") if rel else p)
    bank_entry = bank_snapshot.get(bank_key)
    if t288_entry is not None and cur is not None and t288_entry.get("sha256") != cur:
        raise SystemExit(f"T-292 snapshot mismatch vs T-288: {p}")
    if bank_entry is not None and cur is not None and bank_entry.get("sha256") != cur:
        if p == "/mnt/docs/RECOVERY.md":
            deltas.append({
                "room_path": p,
                "bank_recorded_sha256": bank_entry.get("sha256"),
                "frozen_sha256": cur,
                "reason": "same documented T-286 §11 delta as T-288/T-287; current snapshot equals T-288 frozen snapshot",
            })
        else:
            raise SystemExit(f"T-292 snapshot mismatch vs T-287 bank: {p}")
    files[p] = {
        "room_path": p,
        "local_path": rel,
        "in_room_copy_manifest": present,
        "room_present_expected": present,
        "expected_missing": p in {x for q in holdout for x in q.get("expected_missing_files", [])},
        "exists_local": bool(rel and (ROOT / rel).is_file()),
        "sha256": cur,
        "bytes": (ROOT / rel).stat().st_size if present else None,
        "t288_frozen_sha256": t288_entry.get("sha256") if t288_entry else None,
        "t288_frozen_match": (t288_entry.get("sha256") == cur) if t288_entry else None,
        "bank_snapshot_key": bank_key if bank_entry else None,
        "bank_recorded_sha256": bank_entry.get("sha256") if bank_entry else None,
    }

snap = {
    "schema": "herness.external-use-1.t292.sources-snapshot.v1",
    "task": "T-292",
    "split": "holdout",
    "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
    "git_head": head(),
    "bank_path": "lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json",
    "bank_sha256": sha(BANK),
    "history_path": "intake/history.jsonl",
    "history_sha256": sha(HISTORY),
    "t288_frozen_snapshot_sha256": t288.get("frozen_snapshot_sha256"),
    "t288_snapshot_file_sha256": sha(T288_SNAP),
    "t288_snapshot_path": "lab/tasks/T-288-evidence/sources-snapshot.json",
    "room_manifest_sha256": sha(ROOT / "lab" / "room.json"),
    "files": files,
    "per_question": {
        q["id"]: {
            "type": q["type"], "provenance": q["provenance"],
            "expected_files": q["expected_files"],
            "expected_missing_files": q.get("expected_missing_files", []),
            "prompt_sha256": hashlib.sha256(q["text"].encode("utf-8")).hexdigest(),
            "source": q["source"],
        }
        for q in holdout
    },
    "deltas_vs_t287_bank_snapshot": deltas,
}
snap_canon = json.dumps({"files": files, "per_question": snap["per_question"]}, ensure_ascii=False, sort_keys=True).encode("utf-8")
snap["frozen_snapshot_sha256"] = hashlib.sha256(snap_canon).hexdigest()
(EV / "sources-snapshot.json").write_text(json.dumps(snap, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

plan = {
    "schema": "herness.external-use-1.t292.run-plan.v1",
    "task": "T-292",
    "status": "preregistered_not_yet_run",
    "created_at_utc": datetime.now(timezone.utc).isoformat(),
    "owner_authorization": "Owner authorized EXTERNAL-USE-1 from history; T-292 holdout batch authorized by lead after T-288/289 dev frozen and T-290/291 BUG-024 host fix deployed",
    "scope": "ONLY holdout half U07..U12 (EXTERNAL-USE-1-D07..D12) from frozen T-287 bank; dev U01..U06 not selected/not rerun; no scoring/tuning",
    "questions": [
        {"id": q["id"], "type": q["type"], "provenance": q["provenance"],
         "prompt_sha256": hashlib.sha256(q["text"].encode("utf-8")).hexdigest(),
         "expected_files": q["expected_files"], "expected_missing_files": q.get("expected_missing_files", [])}
        for q in holdout
    ],
    "order": [q["id"] for q in holdout],
    "runner": {
        "script": "C:/111/herness-lab/e2e-headless.ps1",
        "command": "e2e-headless.ps1 -QuestionsPath C:/111/herness/lab/tasks/T-292-evidence/questions-holdout.json -Suite rough -OutDir C:/111/herness/lab/tasks/T-292-evidence/raw-holdout -TimeoutSec 420",
        "temp_ports": [8792, 8797],
        "single_flight_lock": "C:/111/herness-lab/ops/harness.lock",
        "temp_root_pattern": "C:/111/herness-lab/temp-e2e-<stamp>",
        "active_root_never_used": True,
        "batch": "one invocation, six asks sequentially, no retries/reruns",
    },
    "budget": {"max_steps_per_question": 24, "timeout_s_per_question": 420, "asks": 6},
    "tools": {"allowed": ["list", "read", "search"], "forbidden": ["write", "shell"], "room_ui_criteria": "max_steps=24, max_allowance=0.1, must_not_call=['write'], tools=['search','list','read']"},
    "frozen_snapshot_sha256": snap["frozen_snapshot_sha256"],
    "same_snapshot_as_t288": {
        "t288_frozen_snapshot_sha256": t288.get("frozen_snapshot_sha256"),
        "overlapping_files_match": all(f["t288_frozen_match"] is True for f in files.values() if f["t288_frozen_sha256"]),
        "additional_holdout_files_from_t287_bank": sorted(
            p for p, f in files.items() if f["t288_frozen_sha256"] is None and f["room_present_expected"]
        ),
        "note": "All overlapping files equal T-288 frozen hashes; `/mnt/STATUS.md` and `/mnt/NOT-CLAIMED.md` are additional holdout files matching T-287 bank observed hashes; `/mnt/docs/RECOVERY.md` is the same frozen T-288 version (T-286 §11 delta vs older T-287 observed value).",
    },
    "code_context": {"head": head(), "bug024_host_fix": "T-290/T-291 deployed; temp copy uses HEAD including bin/answer_finalization.py"},
    "preserve": {
        "outdir": "lab/tasks/T-292-evidence/raw-holdout",
        "per_question": ["raw result row", "stream-<idx>.jsonl", "journal-<idx>.bin", "telemetry", "raw answer and user message files"],
        "run_files": ["result.json", "telemetry.jsonl", "stream.jsonl", "journals", "user-message.json", "room_ui logs", "e2e-console"],
        "no_rerun": "If any row fails/truncates/unknown or runner aborts, preserve rows and stop; do not retry or rerun.",
    },
    "preconditions_required": [
        "lock absent, temp ports 8792/8797 free, active 8791 PID 9624 + GUI 31092 + warm 26260/qemu 9900 untouched",
        "python bin/active_guard.py --root C:/111/herness returns rc0",
        "bank sha256 50f7f4c43480a285c3124091cbdb01d5ea74ffd02e13308e0596ff689caff577; history sha256 e5c10f3714b3ed5c67ad612597262f5a10722868fd4bd89a4f82c7df23ee450e",
        "holdout snapshot equals T-288 frozen snapshot for all overlapping files; additional STATUS/NOT-CLAIMED match T-287 bank; only documented RECOVERY delta",
        "HEAD caa8fdd8 with T-290/T-291 BUG-024 host fix; questions-holdout.json has exactly six holdout prompts and no dev prompts",
    ],
    "stop_conditions": [
        "lock present / temp port occupied / active guard blocked / snapshot or bank hash mismatch / runner aborts",
        "then do not rerun; save preconditions/partial logs, report honest stop",
    ],
    "evaluation": "No scoring/adjudication/tuning/impact claim in T-292; preserve raw rows for separate adjudication",
    "limits": ["live holdout asks on temp stand only; not rollout/M1/owner acceptance", "no prompt/bank/default/sealed/accept/loopmod/gates/active/dev changes"],
}
(EV / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

md = [
    "# T-292 — EXTERNAL-USE-1 holdout batch plan (pre-registered)",
    "",
    f"- Created: {plan['created_at_utc']}",
    f"- HEAD: `{snap['git_head']}` (includes T-290/T-291 BUG-024 host finalization fix)",
    f"- Bank sha256: `{snap['bank_sha256']}`; history sha256: `{snap['history_sha256']}`",
    f"- Holdout frozen snapshot sha256: `{snap['frozen_snapshot_sha256']}`",
    f"- T-288 frozen snapshot reference: `{t288.get('frozen_snapshot_sha256')}`; overlapping files match={plan['same_snapshot_as_t288']['overlapping_files_match']}",
    "- Scope: **ONLY holdout U07..U12** (EXTERNAL-USE-1-D07..D12); dev U01..U06 not selected, not rerun; no scoring/tuning.",
    "- Order: U07, U08, U09, U10, U11, U12 — one invocation, exactly six `/ask`, no retries/reruns.",
    "- Temp stand: room_ui **8792**, warm **8797**, single-flight lock `C:/111/herness-lab/ops/harness.lock`, temp root `temp-e2e-<stamp>`. Active 8791 PID 9624/GUI 31092 untouched.",
    "- Budget: max_steps 24 / timeout 420s per question; tools allowed list/read/search, write forbidden; shell not in tool set.",
    "- Frozen docs: see `sources-snapshot.json`. Overlapping files equal T-288 frozen hashes; additional `/mnt/STATUS.md` and `/mnt/NOT-CLAIMED.md` match T-287 bank; only documented RECOVERY T-286 §11 delta remains.",
    "- Preserve raw result/stream/journal/telemetry/answers per question; no retries if failed/truncated — stop and report honestly.",
    "- Evaluation/adjudication: **separate**; no acceptance/scoring/impact claim in T-292.",
    "",
    "| id | type | provenance | expected files | missing expected |",
    "|---|---|---|---|---|",
]
for q in holdout:
    md.append(f"| {q['id']} | {q['type']} | {q['provenance']} | {', '.join(q['expected_files'])} | {', '.join(q.get('expected_missing_files', [])) or '—'} |")
md += ["", "## Preconditions", ""] + [f"- {p}" for p in plan["preconditions_required"]]
md += ["", "## Stop conditions", ""] + [f"- {p}" for p in plan["stop_conditions"]]
(EV / "plan.md").write_text("\n".join(md) + "\n", encoding="utf-8")

print(json.dumps({
    "holdout_ids": [q["id"] for q in holdout],
    "head": snap["git_head"], "bank_sha256": snap["bank_sha256"],
    "history_sha256": snap["history_sha256"],
    "frozen_snapshot_sha256": snap["frozen_snapshot_sha256"],
    "snapshot_files": len(files), "deltas": deltas,
    "additional_files": plan["same_snapshot_as_t288"]["additional_holdout_files_from_t287_bank"],
    "questions_path": str(EV / "questions-holdout.json"),
}, ensure_ascii=False, indent=2))
