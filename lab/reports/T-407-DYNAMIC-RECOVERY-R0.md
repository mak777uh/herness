# T-407 — Dynamic Recovery R0: PARTIAL / FAIL (not acceptance)

**Date:** 2026-12-19. **Owner:** qwen-evidence. **Scope:** prereg and bounded prototype; not production Recovery.

## Decisive primary run

`C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe -B tests/t407_dynamic_recovery.py --out C:/111/herness/lab/tasks/T-407-evidence --runs 1`

Result: **passed 2, failed 12, returncode 1**; 14 cases, elapsed 3.721 s.
See [summary](../tasks/T-407-evidence-probe/summary.json), [preserved per-case JSONL](../tasks/T-407-evidence-probe/cases.jsonl).
Archived log SHA-256 `352b80d20d7b2aca1da216791f390c5acd0f37a1cdb0282724c8902e454112b9`. The original failed suite is preserved, not replaced by a green run.
Per-case JSONL SHA-256 `46e0486fdc366341330fe521135360b1a17fc8b771c2780c328ef27f1e92bafb`.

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
