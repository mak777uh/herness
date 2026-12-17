# T-294 — BUG-025 P1: EXTERNAL-USE-1 bank room-path audit + corrected v2 future-pilot bank

**Verdict: PASS (fixture fix; no LLM rerun; no frozen T-287/T-288/T-292 data rewritten; no active/GUI/history edits).** Actual-room audit found exactly three unexpected path mismatches in T-287 bank: U08/U09/U12 name `/mnt/STATUS.md`, which is absent in the room; actual path is `/mnt/docs/STATUS.md` (lab/room.json copies `docs` to `/mnt/docs`). Corrected versioned **BANK v2** is a **future pilot only** and explicitly **not unseen holdout**.

## Audit against actual `lab/room.json`

- Frozen T-287 bank: `lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json` sha256 `50f7f4c43480a285c3124091cbdb01d5ea74ffd02e13308e0596ff689caff577` (unchanged).
- Room manifest: `lab/room.json` sha256 `457f7e9c4a7c2e4a5340b42eda256eff149af3e9709d4d31aee51a75acd3db6c`; copy destinations include `docs` -> `/mnt/docs`, plus root `README.md`/`NOT-CLAIMED.md`/`CLAIMS.md`; no root `/mnt/STATUS.md`.
- Bank expected-path entries: 3 unexpected mismatches, **only** U08/U09/U12 `/mnt/STATUS.md` -> `/mnt/docs/STATUS.md`; 3 intended missing entries preserved: U03 `/mnt/parts/VecDHT/README.md`, U09 `/mnt/lab/ISSUES.md` and `/mnt/lab/tasks/board.json`. All other expected paths are covered by the room manifest. Snapshot keys already use `/mnt/docs/STATUS.md`, which is covered.
- Raw T-292 confirmation: U09 and U12 journals contain `S10_NOT_FOUND: нет /mnt/STATUS.md`; U08 never reached STATUS before truncation (U08 still has the same fixture mismatch). T-292's precondition checked local snapshot existence, not actual room copy destination; that is the source of BUG-025. Full machine-readable audit: `path-audit.json`.

## Corrected versioned bank

- New `lab/reports/EXTERNAL-USE-1-HISTORY-BANK-v2.json` (sha256 `977e182e89207aef496f7521c9ac2da34ac224e126bb0045f6c3a39f75f1994d`) and human summary lab/reports/EXTERNAL-USE-1-HISTORY-BANK-v2.md.
- v2 `schema=herness.external-use-1.history-bank.v2`, `bank_version=v2`, `supersedes` v1 sha, provenance includes source bank/history/room manifest sha and correction rule. **Only U08/U09/U12** questions differ from v1: prompt and expected_files replace `/mnt/STATUS.md` with `/mnt/docs/STATUS.md`; each corrected question preserves original v1 fields in `v1_frozen`; U09 `expected_missing_files` (lab ISSUES/board) unchanged. All other questions JSON-equal to v1.
- v2 `run_plan.status=not_run_corrected_v2_future_pilot`, 0 live calls; provenance/run_plan/limits explicitly state **future pilot only, not unseen holdout**, not for tuning/rollout/release/impact. Corrections list has only three entries.
- v2 MD declares future-pilot status, corrections, room-manifest audit, U09 residual, and not-unseen-holdout rule.
- **No overwrite:** v1 JSON and T-287/T-288/T-292 raw/evidence manifests remain unchanged; T-288/T-292 manifest verification covers 60 files each, all hashes pass. No T-294 LLM ask/rerun (0 calls).

## Actual-room precondition checks (`verify_v2.py`, 26/26)

Checks include: v1 byte hash unchanged; room manifest hash; v2 version/supersedes/provenance; final status/0 live calls and not-unseen rule; only U08/U09/U12 changed; corrected prompts/expected_files; preserved v1_frozen and U09 intended missing; actual room manifest covers `/mnt/docs/STATUS.md` and **not** root `/mnt/STATUS.md`; all v2 non-missing expected files covered; all v2 expected_missing absent by manifest; raw T-292 journal confirmation; frozen T-288/T-292 manifest hashes; v2 markdown declarations. Evidence: `verify-v2.json`, `verify-v2.txt`, `verify-v2-run.txt`, `path-audit.json`, `path-audit.txt`.

## Resolution & residual

- BUG-025 closed as **fixture fixed in v2 future-pilot bank** in `C:\111\herness-lab\ISSUES.md`; audit report documents exact path/corrections and no frozen-data rewrite.
- **Residual:** U09 `/mnt/lab/ISSUES.md` and `/mnt/lab/tasks/board.json` remain intentionally missing in the room (prompt must say so; lab/room manifest does not copy lab files); U08/U09/U12 in frozen v1/T-292 remain partially answerable due the original path mismatch and are not rescored here. v2 is **not executed/validated live**; any future corrected pilot must be separately authorized and labeled future/corrected pilot — it cannot be counted as unseen holdout, and no impact/rollout/release/M1 claim is made.
- No active/GUI/history/root edits, no prompt/bank overwrite, no sealed/accept/gates/loopmod changes; only v2 bank files and T-294 evidence/issue close.

Evidence: `REPORT.md`, path-audit.json/.txt, `make_bank_v2.py`, `make-v2.txt`, `verify_v2.py`, verify-v2.json/.txt, `verify-v2-run.txt`, `ISSUES-after.txt`, `update_issues.py`, corrected bank v2 JSON/MD, frozen v1 bank.
