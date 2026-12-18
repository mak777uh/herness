# Task lifecycle reliability — T-346 (design + slice 1)

**Status:** design + implemented slice 1 (board optimistic revision / interprocess lock / crash-safe save + locked claim retry) and slice 2 (T-352 transactional claim + append-only dispatch outbox, idempotent deliver/ack, read-only recovery probe). Lease/heartbeat/expiry (slice 3) is specified here but **not implemented yet**; no new powers, statuses, agents, network or active paths.

Context: `docs/AUTONOMY-AUDIT-R0.md` §3 identifies (a) separate board/dispatch writes with lost-wake risk, (b) `TaskBoard.save` temp+rename without interprocess lock/lost updates, (c) no lease/heartbeat/expiry. Existing lifecycle and owner/read-only boundaries stay as-is.

## Implemented slice 1 (T-346)

- `core/task_protocol.py`:
  - `TaskBoard.load` records the SHA-256 of the exact file bytes in a private, non-serialized `_source_sha256`.
  - `TaskBoard.save` takes a per-board interprocess lock (`board.json.lock`; POSIX `fcntl.flock`, Windows `msvcrt.locking`), checks the current file digest against `_source_sha256`, and refuses a stale writer with `TaskBoardConflict` (subclass of `TaskProtocolError`). New in-memory boards (no loaded digest) keep the old fixture behaviour.
  - Save writes a unique temp file in the target directory, fsyncs, then atomically `os.replace`s it under the lock; on failure the temp is removed and original bytes are intact. OS releases the lock on crash; the lock file itself is retained (deleting it would race).
  - `TaskBoard.mutate(path, action, attempts=8)` reloads/validates, applies the action, saves, and retries only `TaskBoardConflict`; semantic errors (e.g. task already claimed) propagate. No rollback of caller objects.
  - CLI `claim`, `finish`, `plan` use `mutate`, so concurrent different claims are retried, while concurrent claims of the same task produce exactly one winner and the others fail on `claim` state after reload. Other mutating CLI commands remain locked-at-save (fail-closed on conflict) for now.
- Tests tests/t346_lifecycle_cases.py (8/8, wrapped in `tests/test_contracts.py`): two stale writers (second refused, no lost update); six concurrent same-task claims (exactly one rc0, board valid); four concurrent different-task claims (all succeed via retry); simulated crash before replace (old bytes intact, no temp left, lock released, fresh save succeeds); retry helper retries conflict but not semantic errors; digest not serialized.
- Compatibility: `TaskBoard.as_dict()` unchanged, existing board schema/status/verdict/owner/read-only boundaries unchanged; old in-memory `TaskBoard(...).save()` fixtures still work; no new dependencies.

## Implemented slice 2 (T-352) — transactional claim + append-only outbox

**Storage.** Default outbox is sibling to the board: `<board-stem>.outbox.jsonl` (e.g. lab/tasks/board.outbox.jsonl); `--outbox` overrides. Append-only JSONL records, schema `herness.taskdispatch.outbox.v1`:

- `claim.dispatch`: `schema, kind, event_id, task_id, owner, claimed_at, message`. `event_id = evt-<sha256("herness.taskdispatch.claim.v1\n" + task_id + "\n" + owner + "\n" + claimed_at)>` — deterministic across processes/retries; no UUID/time randomness.
- `claim.ack`: `schema, kind, event_id, ack_id, by, acked_at, note`; `ack_id = ack-<event_id>`; at most one ack per event. Unknown fields, bad kinds, duplicate event ids/acks, ack-before-event, non-deterministic event_id are rejected on load (fail-closed).

**Commit protocol (`core/task_dispatch.py`).** With `write=True`, hold the existing board interprocess lock; load/validate the board; compute claims (same D-136 filtering and T-347 status semantics); call `board.save_locked(path)` (same optimistic digest check + atomic replace); then append deterministic `claim.dispatch` records under the outbox lock; then write `dispatch.json` atomically as a projection. `board.save_locked` is the same save logic used by `TaskBoard.save`/`mutate` without re-acquiring the non-reentrant lock. Crash windows:

1. **Before board commit** — board remains open; no outbox event (no phantom claim/dispatch).
2. **After board commit, before outbox append** — board is claimed; read-only probe reports `missing_events` (the deterministic event can be derived); `task_outbox.py repair --apply` appends only missing deterministic events, board untouched.
3. **After outbox append, before dispatch.json** — probe reports `pending_delivery`; `deliver` reads from the outbox, so lost wake is recoverable without the projection.

The board remains the source of truth; outbox never edits board fields. Existing Task schema/fields are unchanged; no lease fields.

**Read-only probe / idempotent deliver+ack.** `python bin/task_outbox.py probe --board ... [--json]` is read-only; it reports active claims, missing deterministic events, mismatched events, orphaned events (event outside active claims), pending delivery and `ok` (exit 0 iff clean; exit 1 on findings). `pending` lists unacked events. `deliver EVENT_ID` returns the deterministic payload/message without sending anything and is repeatable byte-identically. `ack EVENT_ID --by lead` appends exactly one ack (repeat returns existing ack; no new line). Duplicate `append_event` with identical content is a no-op; same event_id + different content is rejected. `repair` without `--apply` is read-only dry-run; `repair --apply` appends missing events only (no external send/LLM/agent, no board edit). No automatic delivery is added; lead uses its existing send_message path with the event payload.

**Tests (tests/t352_outbox_cases.py, 22/22, wrapped in `tests/test_contracts.py`):** deterministic event ids/messages; probe read-only; duplicate delivery payload; repeated ack no new line; duplicate event idempotent/conflicting content rejected; crash after board commit before outbox (probe missing, explicit repair deterministic/idempotent, deliver+ack); lost wake after outbox append before dispatch.json (probe pending, deliver/ack); crash before board commit (open/no phantom); stale writer refused; strict parser; CLI probe/deliver/ack exit semantics; D-136 unclassified/question gate; Task schema unchanged. Regression: T-346 8/8, T-347 25/25, existing T-125 dispatch wrapper green. Local full `test_contracts.py` stops at unrelated local T-263 saved-row artifact (same as T-350).

**Slice 2 boundaries:** no automatic send/delivery; no new agents/LLM/network; no lease/heartbeat/expiry/reaper (slice 3 separate); `dispatch.json` is a projection only, not a second source of truth; no production board/outbox mutated by tests.

## Design — lease / heartbeat / expiry (next slice)

- Optional task fields (backward-compatible default `null`): `lease_owner`, `lease_generation` (monotonic integer), `lease_until` (UTC ISO), `heartbeat_at`. Existing tasks validate unchanged when fields absent; `Task.as_dict` only adds fields when present (or schema version bump with migration; decide before implementation).
- Claim sets `lease_owner=owner`, `lease_generation += 1`, `lease_until=now+ttl` (default from criteria/owner; no implicit unlimited lease for new claims). Heartbeat extends only when caller is current owner+generation and board revision matches; stale heartbeat refused.
- Expiry is **not** an implicit power: a read-only probe reports expired leases; reaping/requeue is explicit lead/owner command, checks generation and emits an audit event. Recovery never overwrites newer claim. Clock comes from UTC host clock; use single `utc_now`; no network.
- Outbox/lease interaction: dispatch ack and lease generation are independent; claimed-but-unacked is recoverable from board; lease expiry with unacked event requeues same event id for idempotent delivery.

## Safety / boundaries

- No new powers, agents, cells, network, keys, active root/GUI/intake; no change to owner-gated actions or verdict/accept semantics; no weakening of gates. Locking is fail-closed: conflict = error, not silent overwrite. Board schema/read-only behavior remains compatible until an explicit schema migration.
- Remaining slice 2: outbox protocol + lost-wake/recovery tests; slice 3: lease/heartbeat/expiry/reaper tests. Each needs a prereg/lead review before enabling automatic reaping or external delivery.
