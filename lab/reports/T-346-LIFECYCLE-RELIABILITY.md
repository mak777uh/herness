# T-346 — task lifecycle reliability: design + slice 1 (board lock/revision/crash-safe save)

**Status: PASS design + smallest implemented/tested slice; outbox/idempotent delivery and lease/heartbeat/expiry are design-only (not enabled).** No new powers, agents, network, active paths, or statuses; owner/read-only boundaries and verdict/accept semantics unchanged.

## Slice 1 implemented

- `core/task_protocol.py`:
  - `TaskBoard.load` stores the SHA-256 of the exact file bytes in private `_source_sha256` (not serialized).
  - `TaskBoard.save` acquires a per-board interprocess lock (`board.json.lock`, POSIX `fcntl.flock` / Windows `msvcrt.locking`), compares current file digest to `_source_sha256`, and raises `TaskBoardConflict` (subclass of `TaskProtocolError`) on stale write. Loaded boards are optimistic-CAS; new in-memory fixtures (`TaskBoard(...).save`) remain compatible.
  - Writes unique temp in target dir, fsync, then atomic `os.replace` under the lock; crash before replace leaves original bytes intact, temp removed on exception, OS releases lock. Lock file retained (no unlink race).
  - `TaskBoard.mutate(path, action, attempts=8)` reloads/validates and retries only optimistic conflicts; semantic errors (already claimed, wrong owner) propagate.
- `bin/task_protocol.py`: `claim`, `finish`, `plan` now use `TaskBoard.mutate`, so concurrent different-task claims retry instead of losing one; concurrent same-task claims have exactly one winner and losers fail on state after reload. Other mutating commands still fail closed at save on conflict (not retried yet).
- docs/TASK-LIFECYCLE-RELIABILITY.md: design covering outbox/idempotent delivery (event_id, ack, replay, lost-wake recovery), optional lease/heartbeat/expiry fields and explicit leader/owner reaping (not implemented/enabled), plus safety boundaries and next slices.
- Tests tests/t346_lifecycle_cases.py **8/8**: stale-writer refusal/no lost update; six concurrent same-task claims (one rc0, board valid); four concurrent different-task claims (all rc0 via retry); simulated crash before replace (bytes intact, no temp, lock released, next save works); mutate retry only on conflict; digest not serialized. Wrapped in `tests/test_contracts.py`.
- Compatibility: `plan_cases` **35/35**, `task_scope_cases` **20/20**, `task_protocol.py validate` OK (246 tasks, schema valid). Existing board schema/status/verdict/owner/read-only boundaries unchanged; no new dependencies.
- Local `test_contracts.py` currently stops at T-157 due concurrent T-349 working-tree loopmod pins (`loopmod W03 R19` mismatch), unrelated to T-346; T-346 helper itself is 8/8 and plan/task-scope pass. T-348/T-349 concurrent edits were not staged.

## Design-only (not implemented/enabled)

- Atomic claim+dispatch outbox: outbox event `event_id`, task/owner/board revision/message, queued/acked; single locked transaction with board (or deterministic pending-event derivation) so a claim cannot exist without a replayable message; idempotent delivery/ack; lost-wake replay; no automatic agent capability.
- Lease/heartbeat/expiry: optional `lease_owner`, `lease_generation`, `lease_until`, `heartbeat_at`; heartbeat only for current owner/generation/revision; expiry reported read-only, explicit lead/owner reaper checks generation and audits; no silent requeue or new powers. Schema migration decision needed before enabling.
- Slice 2/3 tests (lost wake/crash/expiry/requeue) and prereg/lead review before automatic reaping or external delivery.

## Evidence / checks

- lab/tasks/T-346-evidence/t346-cases.log (8/8), `plan-cases.log` (35/35), `task-scope-cases.log` (20/20), `test-contracts.log` (blocked locally by concurrent T-349 T-157 loopmod pin; not a T-346 failure).
- docs/TASK-LIFECYCLE-RELIABILITY.md; report mirror herness-lab reports.
- No new powers/network/activation; no changes to loopmod/accept/policy/owner gates; QF-hold T-317 NO-GO; T-318 blocked. Lead review requested before slice 2.
