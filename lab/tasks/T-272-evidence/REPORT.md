# T-272 — explicit STATUS release families + CI gate SHA validation

**Verdict: PASS.** Commit head at finalize: 049a8ac529af6b5c13265799db17deedf6657781. No active/release/sealed/workflow changes; no live STATUS update; tests are offline.

## Problem

After 0279fad the status script selected releases only by ad-hoc exclusions: full stable allowed unknown tags and did not cleanly exclude UI families, UI selected any `ui-v*` without a stable-family boundary, and CI always took the latest gates workflow run without comparing its head SHA to the current commit. Draft/prerelease/unknown could therefore affect stable/UI stable output; a newer old-SHA workflow could be shown as CI for current main.

## Fix in scripts/update_status.py

- `classify_release` / `select_release_families`: explicit non-overlapping families **full_stable** `vX.Y.Z` (never `ui-v`), **full_rolling** exact `daily`, **ui_stable** `ui-vX.Y.Z`, **ui_rolling** exact `ui-daily`. Drafts never qualify; prerelease and unknown tags never enter stable/UI stable (exact rolling tags may be prerelease for nightly semantics); stable chooses the highest numeric version, not API order; selections are independent (later UI or newer rolling does not displace runtime stable).
- `select_ci_run(runs, commit_sha)`: exact `head_sha ==` full current commit SHA; gates runs fetched with per_page=100; no fallback to latest run; no matching run → `CI gates: —` (old run URL never shown).
- STATUS facts now show both **Full bundle stable/rolling** and **UI stable/rolling** (`ui-daily` visible); `main()` writes only STATUS and never queries the old `herness-ui` repository.
- No release/publication/active/sealed/workflow changes; tests replace `api` with in-memory fixtures and point `STATUS` at a temp file.

## Offline fixtures: tests/t272_update_status_cases.py — 18/18

Covers: explicit family classification/non-overlap; UI published later than runtime; rolling daily/ui-daily newer than both selected independently; draft + prerelease + unknown tags absent from stable/UI stable; numeric version order (0.10 > 0.9); old herness-ui endpoint absent (fake raises if called); latest CI run on old SHA only → CI `—` and old URL absent; same current SHA matching run selected even when listed after a newer old-SHA run; temp STATUS facts/focus preserved. `test_contracts.py` now includes T-272 and passes **84/84**; py_compile OK.

## EXTERNAL-USE-1 protocol draft

Saved lab/reports/EXTERNAL-USE-1.md. It is a draft only: no owner questions asked or sent, no owner/participant sessions scheduled, no runs. It defines staged owner-as-first-independent-receiver protocol with pre-written acceptance, owner verification, quality/safety/cost guards and open owner decisions. It does not alter active/release/sealed state.

Evidence: lab/tasks/T-272-evidence/ (t272-tests.txt, test-contracts.txt, code.diff, summary.json, REPORT.md). Seal/pointers 0; CI pending at finalize.
