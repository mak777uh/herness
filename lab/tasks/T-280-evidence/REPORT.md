# T-280 — BUG-014 P0 orphan-recovery backend (offline, no live/active changes)

**PASS (offline backend + temp tests + integration plan).** New host module `core/orphan_recovery.py` and CLI `bin/orphan_recover.py` recover a dead-worker orphan from the saved journal/stream with **zero LLM/network/subprocess calls**. No active root/GUI/intake deleted or modified; no active/GUI/deploy, sealed, accept, gates, loopmod or owner-gated changes. **BUG-014 production fix remains open** until launcher/host calls this backend after restart and active-root verification (owner-gated).

## What was broken (RED)

At baseline 27671132 there was no `core/orphan_recovery.py`, `bin/orphan_recover.py` or T-280 test; baseline `bin/room_ui.py::recover_pending_intake` only upserts pending history rows and leaves intake pending. No verdict/answer recovery or consume path existed. `red-before-fix.txt` records baseline tree and observed BUG-014 evidence (intake T-20261215T173846-aa9b010f remained; stream done UNKNOWN 458.1 s; raw empty).

## Implemented

- `recover_orphans(root, apply=False, now=..., worker_alive=..., min_age_sec=300, stream_grace_sec=120)` and CLI `bin/orphan_recover.py --root <root> [--apply]` (dry-run default, JSON report).
- Detection: top-level pending intake `T-*.json` + history row `pending:true` + matching `stream.jsonl` `run_start.id`; active guard skips a live worker (`active_guard._active_worker` probe, injectable in tests), young intake (<300s) and fresh unfinished stream (<120s). Skipped/active/no-match candidates are never mutated; no ledger line.
- Complete journal (parse integrity, non-empty `run/end`) → `accept.check(criteria, records)` without any model/subprocess → original verdict `PASS`/`FAIL` + answer from `run/end`; writes `user-message.json` and rebuilt `stream.jsonl` (journal events/usage only from that complete journal + `done`); original journal/answer preserved.
- Incomplete/missing/corrupt journal, missing/empty `run/end`, or unverifiable check → **honest `UNKNOWN`**, empty answer; raw partial journal untouched; no PASS/answer fabrication.
- Consume once: move orphan intake (original bytes) to `intake/done/<name>.json` — never delete; atomically replace history pending row with final `pending:false`, verdict/answer/message, `recovered:true`, source; append one offline ledger line `runs/accept/orphan-recovery.jsonl`. Second call finds no pending intake and appends nothing. Dry-run changes nothing.
- Plan in `ORPHAN-RECOVERY-PLAN.md`: wire after restart via dry-run then `--apply`/`recover_orphans(root, apply=True)` before serving new asks, under existing active guard; separate owner-approved GUI/launcher task. No room_ui/accept/runner changes made here.

## Tests / evidence

- `tests/t280_orphan_recovery_cases.py`: **12/12** — dead worker + complete journal → PASS answer preserved, intake moved not deleted, history final, ledger once, no subprocess (patched to fail); second run recovers 0/appends nothing; incomplete journal → honest UNKNOWN/empty answer/raw journal preserved/consumed once; active guard protects live worker, fresh stream, young intake (skip, no mutation/ledger); dry-run no mutation; CLI `--root --apply`.
- Regressions unchanged: T-267 finalization **20/20**, T-274 UI finalization **15/15**, full test_contracts **88/88**, py_compile rc0.
- No live QEMU/E2E/deploy/active root; no sealed/registry changes. Evidence: `t280-tests.txt`, `t267-regression.txt`, `t274-regression.txt`, `test-contracts.txt`, `red-before-fix.txt`, `ORPHAN-RECOVERY-PLAN.md`, `summary.json`, `code.diff`; seal/pointers 0.
