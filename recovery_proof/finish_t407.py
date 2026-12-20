"""Finalize honest failed/partial T-407 artifacts without mutating raw probe logs."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))


def save(p, s):
    path = ROOT / p
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(s if isinstance(s, bytes) else s.encode("utf-8"))


s = load("lab/tasks/T-407-evidence-probe/summary.json")
c = (ROOT / "lab/tasks/T-407-evidence-probe/cases.jsonl").read_bytes()
assert s["passed"] == 2 and s["failed"] == 12 and s["returncode"] == 1 and len(c.splitlines()) == 14
case_sha = hashlib.sha256(c).hexdigest()
assert b'"returncode": 1' not in c  # JSONL is rows, not the summary
assert s["command"][-4:] == ["--out", "C:/111/herness/lab/tasks/T-407-evidence", "--runs", "1"]
slice_path = "lab/tasks/T-407-evidence-r0/dynamic-slice.json"
records = load(slice_path)
if isinstance(records, list):
    records[-1]["full_recovery_suite_result"] = "FAIL: 2 passed, 12 failed, rc=1; see lab/tasks/T-407-evidence-probe/summary.json"
    save(slice_path, json.dumps(records, ensure_ascii=False, indent=2) + "\n")

report = f"""# T-407 — Dynamic Recovery R0: PARTIAL / FAIL (not acceptance)

**Date:** 2026-12-19. **Owner:** qwen-evidence. **Scope:** prereg and bounded prototype; not production Recovery.

## Decisive primary run

`{ ' '.join(s['command']) }`

Result: **passed {s['passed']}, failed {s['failed']}, returncode {s['returncode']}**; {s['cases_per_run']} cases, elapsed {s['elapsed_s']} s.
See [summary](../tasks/T-407-evidence-probe/summary.json), [preserved per-case JSONL](../tasks/T-407-evidence-probe/cases.jsonl).
Archived log SHA-256 `{s['cases_sha256']}`. The original failed suite is preserved, not replaced by a green run.
Per-case JSONL SHA-256 `{case_sha}`.

## Measured narrow slice

- **R1 prefix / incomplete run:** real separate Python child wrote three observations via core Journal, then exited rc=33 during partial append. `verify_run` found chain ok for its 3-event prefix and a torn tail. In the focused fixture version, the 1074-byte file ended in an incomplete run/end JSON prefix; an explicit copy to quarantine and removal of only that suffix kept all three complete records. Run verdict remains **NO_PASS**; no full recovered PASS is certified by that check.
- **R2 mixed:** frozen HSJ3 fixture contains three records; flip of kind rejected. `tamper/corrupt_middle` and `missing_backup/no_silent_repair` produced expected **typed refusal** without mutating corrupted bytes. `tamper/hash_and_receipt` and modes lease case instead hit `POST_JOURNAL_CHAIN_INVALID`: these are **failures** of the prototype, not expected refusals. Batch did not observe a rehashed chain accepted by existing verifier and its artifact byte replacement raised ContractError; index fragment preserved malformed rows and was left NO_PASS.
- **R3 not established end-to-end:** native Windows `taskkill /F /T` on exact isolated child returned 0 and child rc=1; old v1 projection survived. Killed before rename, not an observed native kill at atomic replace instruction. Prototype crash/replay cases also failed.
- **R4 not established:** actor/mode design, but positive SELF_REPAIRED / OWNER_REPAIRED / EXTERNAL_RESCUE end-to-end outcomes not proven by full suite. Batch host append child rc=35 but no torn anchor: batch did not reach its intended fault; not evidence.

## Failed cases remain failures

child/journal_torn, child/index_torn, child/host_anchor_torn, child/terminate_replacement;
tamper/hash_and_receipt; modes/self_owner_external; missing_or_stale_projection;
wrong_signer_and_lease_fencing; all four real_child_* stage/replay/partial/missing-backup cases.
These include scaffold faults and unresolved integration gaps. STUCK_GUARD stopped repeated edits to the primary
test; focused controls were separated to `recovery_proof/`. Its producer rc=0 does not negate primary rc=1.

## Limits / next work

Test-owned symmetric MAC is not root-of-trust or owner identity; simulated mode labels are not production modes.
No directory fsync is supported on Windows, and crash-consistent rename/power loss plus production MTTR are not shown.
No secrets, active prod/root/GUI/history/loopmod/gates modified; no new agents.
Next: fixture-only fixes to matrix in [prereg](../../docs/DYNAMIC-RECOVERY-R0.md), independent retest with typed refusal vs unexpected exception.
"""
save("lab/reports/T-407-DYNAMIC-RECOVERY-R0.md", report)
files = ["docs/DYNAMIC-RECOVERY-R0.md", "tests/t407_dynamic_recovery.py", "recovery_proof/t407_batch.py",
         "lab/tasks/T-407-evidence-probe/summary.json", "lab/tasks/T-407-evidence-probe/cases.jsonl",
         "lab/tasks/T-407-evidence-r0/dynamic-slice.json", "lab/tasks/T-407-evidence-r0/focused-run.log"]
evidence = [{"kind": "test", "ref": f"tests/t407_dynamic_recovery.py primary raw run 2/14 passed, rc=1: lab/tasks/T-407-evidence-probe/summary.json; cases_jsonl_sha256={case_sha}", "rc": 1},
            {"kind": "test", "ref": "recovery_proof/t407_batch.py focused bounded slice rc=0, NOT full recovery PASS; captured outcomes in lab/tasks/T-407-evidence-r0/dynamic-slice.json", "rc": 0}]
for f in files:
    p = ROOT / f
    evidence.append({"kind": "file", "ref": f, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
result = {"verdict": "PARTIAL", "ui_impact": "no", "evidence": evidence,
          "reason": "Honest PARTIAL/FAIL integration proof: primary 2/14 passed rc=1; actual abrupt child journal prefix + explicit quarantine produced tight incomplete-run NO_PASS, frozen HSJ3 negative control and some typed refusals observed. Never a claim of passing full recovery.",
          "limitations": "R0 only. 12/14 primary failures, prototype unhandled hash refusal and failed child handshakes not relabeled PASS. No positive end-to-end production recovery or crash-consistent rename/external root claim. Batch host splice failed to create a torn anchor; no production MTTR. No active production/root/GUI/history/loopmod/gates touched; no new agents."}
save("lab/tasks/T-407-result.json", json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print("accepted result PARTIAL; evidence files:", len(files))
