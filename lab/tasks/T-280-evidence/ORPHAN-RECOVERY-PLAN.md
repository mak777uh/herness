# T-280 / BUG-014 — orphan recovery backend: design and integration plan

**Status:** offline backend + CLI implemented and tested; **no active root/GUI/deploy changes**. BUG-014 production fix remains owner/deploy-gated until a launcher/host hook runs this backend after restart and the active root is verified.

## Problem

BUG-014: GUI deployed/restarted during an active run; worker died, accept-run was orphaned. Stream ended `done UNKNOWN` after 458.1s, raw answer empty, intake/T-20261215T173846-aa9b010f.json remained, history stayed pending. T-267 `accept_finish.recover_delivery` only retries delivery after an executed journal; `room_ui.recover_pending_intake` only upserts pending rows and never recovers a verdict/answer or consumes intake. There was no orphan detector/adapter.

## Backend (new, host-only)

- `core/orphan_recovery.py::recover_orphans(root, apply=False, ...)`
- `bin/orphan_recover.py --root <root> [--apply]` (dry-run by default; JSON result on stdout).

Safety/detection order per `intake/T-*.json`:

1. Valid criteria with non-empty `task`; not already in intake/done; history row exists with `pending: true`.
2. Current `runs/accept/stream.jsonl` has `run_start.id == intake stem` (exact run match; otherwise `no_matching_run_stream`, untouched).
3. **Active guard:** `active_guard._active_worker()` worker probe (or injected `worker_alive` in tests) — live worker → skip. Intake younger than `min_age_sec` (default 300s) → skip; unfinished stream younger than `stream_grace_sec` (default 120s) → skip. No mutation/ledger on active/young/no-match cases.
4. Recovery from saved artifacts only:
   - Test `accept.parse_journal(journal.bin)` integrity (`records.complete`, no tail/problems), require non-empty `run/end`, then run `accept.check(criteria, records)` (pure host check, no subprocess/LLM/network) → original verdict `PASS`/`FAIL` and raw answer from `run/end`. Unverifiable accept check → honest `UNKNOWN`, no answer claim.
   - Incomplete/missing/corrupt journal, missing/empty `run/end` → **honest `UNKNOWN`**, answer `""`; partial journal untouched and not presented as an answer.
   - Write `user-message.json` (existing user_message projection; journal only when complete) and rebuild `stream.jsonl` (`run_start`/`phase` + journal events/usage only when complete + `done` with verdict; no new model/tool actions). No LLM/warm-room call.
5. Consume once: move intake to `intake/done/<name>.json` (original bytes; never delete), atomically replace its history row with `pending:false`, `verdict`, original `answer`/`user_message`, `recovered:true`, `recovery:orphan_journal|orphan_unknown`, `recovery_source`; append one line to `runs/accept/orphan-recovery.jsonl`. Second run finds no pending top-level intake and appends no ledger. Dry-run reports `candidates` but changes nothing.

## Launcher/host integration plan (separate, owner-approved; not done in T-280)

- After GUI/launcher restart (and after any existing `recover_pending_intake()` pending-row upsert), invoke dry-run `python bin/orphan_recover.py --root <root>` and inspect `candidates`/`skipped`; then invoke `--apply` (or call `recover_orphans(root, apply=True)` in the host) once. Run it before accepting new user asks to avoid racing a new `run_start` id, under the host's existing single-instance/active guard. Never run from a live worker; active worker always skips.
- Do not clear/replace active `intake/` manually; no intake deletion, no active-root edits, no sealed/loopmod/accept/gates changes. Do not start/deploy in T-280. Owner should verify on active root that BUG-014's old intake is handled only by the approved hook (original run was never reprocessed/owner-only; do not mass /ask).
- If using room_ui startup: add the call **after** `recover_pending_intake`/before serving asks in a separate GUI/backend task; no room_ui changes in T-280. Keep the existing pending history for active/young runs; backend only acts when guard passes and exact stream id matches.

## Limits / honest claims

- Offline temp tests only; no live QEMU/E2E/deploy; no active root or GUI touched; BUG-014 backend is **not** a production fix until wired/deployed/verified.
- Complete-journal verdict comes from current criteria `accept.check` (no model); incomplete/unverifiable returns UNKNOWN, not a guessed PASS/FAIL. Answer is preserved only from a complete journal.
- Coupled to the single shared `runs/accept` artifact set: exact `run_start.id` must match the pending intake; an overwritten/foreign stream is skipped, not guessed.
- Worker probe uses existing `active_guard._active_worker`; tests inject liveness. Fresh intake/stream thresholds (300s/120s) delay recovery on a very recent dead-worker run by design; tune only with owner approval.
- No source-level crash atomicity across delivery/move/history/ledger; ordering is delivery → move intake → history upsert → ledger append. Tests cover once-only normal path, not power-loss crash injection.
