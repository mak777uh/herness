# EXTERNAL-USE-1 — HISTORY BANK v2 (T-294; corrected future pilot)

**Status: corrected future-pilot bank; NOT RUN in T-294 (0 live LLM calls). Not unseen holdout.** Supersedes T-287 v1 JSON only as a future reference; v1 file is frozen and unchanged.

- v1 bank: `lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json` sha256 `50f7f4c43480a285c3124091cbdb01d5ea74ffd02e13308e0596ff689caff577` (unchanged)
- room manifest: `lab/room.json` sha256 `457f7e9c4a7c2e4a5340b42eda256eff149af3e9709d4d31aee51a75acd3db6c`; copy destinations: `{"CLAIMS.md": "CLAIMS.md", "NOT-CLAIMED.md": "NOT-CLAIMED.md", "README.md": "README.md", "docs": "docs", "lab/failures": "failures", "runs/dump": "runs/dump", "history/gitlog.txt": "history/gitlog.txt"}`
- v2 JSON: `lab/reports/EXTERNAL-USE-1-HISTORY-BANK-v2.json`

## Corrections (BUG-025)

Actual room path for status is `/mnt/docs/STATUS.md` (docs directory copied to `/mnt/docs`); `/mnt/STATUS.md` is absent. Corrected only these three questions' `text` and `expected_files`; original v1 text/expected_files are preserved in `v1_frozen` on each corrected question:

| id | old path | new path | U09 intended missing (unchanged) |
|---|---|---|---|
| U08 | `/mnt/STATUS.md` | `/mnt/docs/STATUS.md` | — |
| U09 | `/mnt/STATUS.md` | `/mnt/docs/STATUS.md` | /mnt/lab/ISSUES.md, /mnt/lab/tasks/board.json |
| U12 | `/mnt/STATUS.md` | `/mnt/docs/STATUS.md` | — |

## Audit / provenance

- v1 path audit against actual `lab/room.json`: 3 unexpected missing entries in rows ['U08', 'U09', 'U12']; intended missing entries 3.
- T-292 raw journals: U09/U12 read `/mnt/STATUS.md` -> `S10_NOT_FOUND`; U08 only read README before truncation. T-293 holdout adjudication found the mismatch; no frozen raw/bank edits.
- v2 all non-missing expected files covered by room manifest: `true` (strict checked). U09 lab files remain intended missing; future pilot must explicitly report them.
- v2 run_plan status `not_run_corrected_v2_future_pilot`; future/corrected reruns cannot be counted as unseen holdout. No LLM rerun, no active/GUI/history changes.

Full 12-question JSON: `lab/reports/EXTERNAL-USE-1-HISTORY-BANK-v2.json`; audit: `lab/tasks/T-294-evidence/path-audit.json` and `REPORT.md`.
