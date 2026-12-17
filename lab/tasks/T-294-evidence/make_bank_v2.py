"""T-294 / BUG-025: build versioned EXTERNAL-USE-1 bank v2 (future pilot; never overwrite v1)."""
from __future__ import annotations
import copy, hashlib, json
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = Path(__file__).resolve().parent
V1 = ROOT / "lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json"
V2 = ROOT / "lab/reports/EXTERNAL-USE-1-HISTORY-BANK-v2.json"
V2MD = ROOT / "lab/reports/EXTERNAL-USE-1-HISTORY-BANK-v2.md"
ROOM = ROOT / "lab/room.json"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


V1_SHA = sha(V1)
ROOM_SHA = sha(ROOM)
assert V1_SHA == "50f7f4c43480a285c3124091cbdb01d5ea74ffd02e13308e0596ff689caff577", V1_SHA
assert not V2.exists() or V2.name == "EXTERNAL-USE-1-HISTORY-BANK-v2.json"
v1 = json.loads(V1.read_text(encoding="utf-8"))
room = json.loads(ROOM.read_text(encoding="utf-8"))
audit = json.loads((EV / "path-audit.json").read_text(encoding="utf-8"))
v2 = copy.deepcopy(v1)
v2["schema"] = "herness.external-use-1.history-bank.v2"
v2["task"] = "T-294 corrected T-287 bank v2 (future pilot only; not unseen holdout)"
v2["status"] = "corrected_v2_future_pilot_not_run"
v2["bank_version"] = "v2"
v2["supersedes"] = {
    "bank": "lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json",
    "task": "T-287",
    "sha256": V1_SHA,
    "frozen_unchanged": True,
    "do_not_overwrite": True,
}
v2["provenance"] = {
    "source_bank": "lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json",
    "source_bank_sha256": V1_SHA,
    "source_task": "T-287",
    "corrected_by": "T-294 (BUG-025)",
    "source_history_sha256": v1.get("history_source", {}).get("sha256"),
    "room_manifest": "lab/room.json",
    "room_manifest_sha256": ROOM_SHA,
    "room_copy": room.get("copy", {}),
    "correction_rule": "Replace only the room path /mnt/STATUS.md with /mnt/docs/STATUS.md in U08/U09/U12 prompts and expected_files. Preserve U09 lab expected_missing_files (ISSUES.md, board.json) and all other v1 fields.",
    "v1_frozen_preserved": True,
    "original_v1_text_and_expected_files_kept_on_corrected_questions": True,
    "not_unseen_holdout": True,
    "run_status": "not_executed_future_pilot_only",
    "no_t294_llm_calls": True,
}
v2["corrections"] = [
    {"question_id": "U08", "from": "/mnt/STATUS.md", "to": "/mnt/docs/STATUS.md",
     "fields": ["text", "expected_files"], "reason": "actual room copies docs/ to /mnt/docs; T-292 raw journal U09/U12 S10_NOT_FOUND for /mnt/STATUS.md; T-293 finding"},
    {"question_id": "U09", "from": "/mnt/STATUS.md", "to": "/mnt/docs/STATUS.md",
     "fields": ["text", "expected_files"], "reason": "same room path mismatch; lab expected_missing_files (ISSUES.md, board.json) unchanged and remain intended missing"},
    {"question_id": "U12", "from": "/mnt/STATUS.md", "to": "/mnt/docs/STATUS.md",
     "fields": ["text", "expected_files"], "reason": "same room path mismatch; raw T-292 journal S10_NOT_FOUND for /mnt/STATUS.md"},
]
v2["room_path_audit"] = {
    "report": "lab/tasks/T-294-evidence/path-audit.json",
    "counts": audit.get("counts", {}),
    "mismatches_v1": audit.get("mismatches", []),
    "intended_missing": audit.get("intended_missing", []),
    "actual_room_path_rule": "lab/room.json copies docs -> /mnt/docs; /mnt/STATUS.md is not a copy destination",
    "v2_expected_paths_checked_against_manifest": True,
    "v2_all_non_missing_expected_covered": False,  # filled after check below
}
corrected = {"U08", "U09", "U12"}
for q in v2.get("questions", []):
    qid = q.get("id")
    if qid in corrected:
        old_text = q.get("text", "")
        old_expected = list(q.get("expected_files", []))
        old_missing = list(q.get("expected_missing_files", []))
        new_text = old_text.replace("/mnt/STATUS.md", "/mnt/docs/STATUS.md")
        new_expected = [("/mnt/docs/STATUS.md" if p == "/mnt/STATUS.md" else p) for p in old_expected]
        assert new_text != old_text and new_expected != old_expected, qid
        q["v1_frozen"] = {"text": old_text, "expected_files": old_expected, "expected_missing_files": old_missing}
        q["text"] = new_text
        q["expected_files"] = new_expected
        q["expected_missing_files"] = old_missing
        q["correction"] = {
            "bug": "BUG-025", "from": "/mnt/STATUS.md", "to": "/mnt/docs/STATUS.md",
            "fields": ["text", "expected_files"], "v1_sha256": V1_SHA,
            "room_manifest": "lab/room.json", "room_manifest_sha256": ROOM_SHA,
            "note": "T-294 v2 correction; v1 bank untouched; U09 lab files remain expected_missing",
        }
        q["notes"] = (q.get("notes") or "") + " T-294 v2: corrected /mnt/STATUS.md -> /mnt/docs/STATUS.md; future pilot only, not unseen holdout."
# Sanity: only the three corrected questions changed from v1 (apart from top-level metadata).
q1 = {q["id"]: q for q in v1["questions"]}
q2 = {q["id"]: q for q in v2["questions"]}
for qid in q1:
    if qid not in corrected:
        assert q1[qid] == q2[qid], qid
# Actual room manifest coverage for v2 non-missing expected files.
def covered(path: str) -> bool:
    if not path.startswith("/mnt/"):
        return False
    rel = path[len("/mnt/"):]
    for source, destination in room.get("copy", {}).items():
        d = str(destination).strip("/")
        if (ROOT / source).is_dir():
            if rel == d or rel.startswith(d + "/"):
                return True
        elif rel == d:
            return True
    return False

uncovered = []
for q in v2["questions"]:
    miss = set(q.get("expected_missing_files", []))
    for p in q.get("expected_files", []):
        if p in miss:
            continue
        if not covered(p):
            uncovered.append({"qid": q["id"], "path": p})
v2["room_path_audit"]["v2_all_non_missing_expected_covered"] = not uncovered
v2["room_path_audit"]["v2_uncovered_non_missing"] = uncovered
assert not uncovered, uncovered
v2["run_plan"]["status"] = "not_run_corrected_v2_future_pilot"
v2["run_plan"]["before_any_run"] = list(v1.get("run_plan", {}).get("before_any_run", [])) + [
    "V2 is future pilot only: T-287 v1 dev/holdout (T-288/T-292) is frozen; corrected reruns must be labeled future/corrected pilot and MUST NOT be counted as unseen holdout.",
    "Precondition must check actual lab/room.json copy destinations (docs -> /mnt/docs), not local snapshot existence; verify raw tool read on temp stand before any live ask.",
    "U09 lab files /mnt/lab/ISSUES.md and /mnt/lab/tasks/board.json remain intended missing in room; answer must explicitly say so; corrected /mnt/docs/STATUS.md is available.",
    "No T-294 live run: no LLM ask, no active/GUI/history changes.",
]
v2["run_plan"]["corrected_v2"] = {
    "status": "future_pilot_not_unseen_holdout", "live_calls": 0,
    "use_for": "future separately authorized corrected pilot only",
    "not_for": "unseen holdout metrics, tuning, rollout/release/impact claims",
}
v2["limits"] = list(v1.get("limits", [])) + [
    "T-294 v2 is a corrected FUTURE-PILOT bank, not executed here. T-287 v1 bank, T-288/T-292 raw holdout/dev answers and T-289/T-293 adjudications remain frozen and untouched.",
    "The only v2 prompt/expected_files corrections are /mnt/STATUS.md -> /mnt/docs/STATUS.md for U08/U09/U12; U09 /mnt/lab/ISSUES.md and /mnt/lab/tasks/board.json remain intentionally missing in the room.",
    "Any corrected v2 rerun is a future/corrected pilot and cannot be counted as unseen holdout; no T-294 live LLM calls or active changes.",
]
V2.write_text(json.dumps(v2, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
md = []
md.append("# EXTERNAL-USE-1 — HISTORY BANK v2 (T-294; corrected future pilot)")
md.append("")
md.append("**Status: corrected future-pilot bank; NOT RUN in T-294 (0 live LLM calls). Not unseen holdout.** Supersedes T-287 v1 JSON only as a future reference; v1 file is frozen and unchanged.")
md.append("")
md.append(f"- v1 bank: `lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json` sha256 `{V1_SHA}` (unchanged)")
md.append(f"- room manifest: `lab/room.json` sha256 `{ROOM_SHA}`; copy destinations: `{json.dumps(room.get('copy', {}), ensure_ascii=False)}`")
md.append(f"- v2 JSON: `lab/reports/EXTERNAL-USE-1-HISTORY-BANK-v2.json`")
md.append("")
md.append("## Corrections (BUG-025)")
md.append("")
md.append("Actual room path for status is `/mnt/docs/STATUS.md` (docs directory copied to `/mnt/docs`); `/mnt/STATUS.md` is absent. Corrected only these three questions' `text` and `expected_files`; original v1 text/expected_files are preserved in `v1_frozen` on each corrected question:")
md.append("")
md.append("| id | old path | new path | U09 intended missing (unchanged) |")
md.append("|---|---|---|---|")
for qid in ("U08", "U09", "U12"):
    md.append(f"| {qid} | `/mnt/STATUS.md` | `/mnt/docs/STATUS.md` | {('/mnt/lab/ISSUES.md, /mnt/lab/tasks/board.json' if qid == 'U09' else '—')} |")
md.append("")
md.append("## Audit / provenance")
md.append("")
md.append(f"- v1 path audit against actual `lab/room.json`: {audit.get('counts', {}).get('unexpected_missing_mismatch_entries')} unexpected missing entries in rows {audit.get('counts', {}).get('unexpected_missing_rows')}; intended missing entries {audit.get('counts', {}).get('intended_missing_entries')}.")
md.append("- T-292 raw journals: U09/U12 read `/mnt/STATUS.md` -> `S10_NOT_FOUND`; U08 only read README before truncation. T-293 holdout adjudication found the mismatch; no frozen raw/bank edits.")
md.append("- v2 all non-missing expected files covered by room manifest: `true` (strict checked). U09 lab files remain intended missing; future pilot must explicitly report them.")
md.append("- v2 run_plan status `not_run_corrected_v2_future_pilot`; future/corrected reruns cannot be counted as unseen holdout. No LLM rerun, no active/GUI/history changes.")
md.append("")
md.append("Full 12-question JSON: `lab/reports/EXTERNAL-USE-1-HISTORY-BANK-v2.json`; audit: `lab/tasks/T-294-evidence/path-audit.json` and `REPORT.md`.")
V2MD.write_text("\n".join(md) + "\n", encoding="utf-8")
print("v2 written", len(v2["questions"]), "questions; v2 sha", sha(V2), "v1 sha", V1_SHA)
print("uncovered", uncovered)
