# Task lifecycle reliability — T-346 (design + slice 1)

**Status:** design + smallest implemented slice (board optimistic revision / interprocess lock / crash-safe save + locked claim retry). Outbox/idempotent delivery and lease/heartbeat/expiry are specified here but **not implemented yet**; no new powers, statuses, agents, network or active paths.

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

## Design — atomic claim + dispatch outbox (next slice, not implemented)

Goal: a claim and its dispatch message cannot diverge on crash or concurrent dispatcher; delivery is idempotent and lost wake can be replayed without an LLM/agent.

- Outbox record (append-only JSONL or per-event files under lab/tasks/outbox/, beside board): `event_id` (stable hash/UUID), `kind="claim.dispatch"`, `task_id`, `owner`, `board_revision` (digest after claim), `message`, `created_at`, `status=queued|acked`, `acked_at`, `attempts`.
- A single locked transaction owns board+outbox: load board with digest, apply claims, compute deterministic assignments, append outbox events, then save board under the same lock; dispatch.json becomes a read-only projection written after commit. If crash before board save, outbox append must be rolled back/not visible (use staging+rename or append after board save with a "prepare" marker; exact protocol to be preregistered). Preferred simpler first implementation: derive pending events from board claims that have no ack (idempotent by `(task_id, claimed_at, owner)`), so no second source of truth.
- Deliverer reads queued/unacked events, sends via the existing lead/send_message capability (not added here), records ack by `event_id`. Duplicate delivery of same `event_id` must be a no-op (receiver-side dedup table/claim record); a crash between send and ack may redeliver, never lose.
- Recovery command is read-only unless `--apply`: lists stale claims/queued events; `--apply` only reclaims/requeues where explicit owner/lead criteria allow. No auto agent creation, no new permissions.

## Design — lease / heartbeat / expiry (next slice)

- Optional task fields (backward-compatible default `null`): `lease_owner`, `lease_generation` (monotonic integer), `lease_until` (UTC ISO), `heartbeat_at`. Existing tasks validate unchanged when fields absent; `Task.as_dict` only adds fields when present (or schema version bump with migration; decide before implementation).
- Claim sets `lease_owner=owner`, `lease_generation += 1`, `lease_until=now+ttl` (default from criteria/owner; no implicit unlimited lease for new claims). Heartbeat extends only when caller is current owner+generation and board revision matches; stale heartbeat refused.
- Expiry is **not** an implicit power: a read-only probe reports expired leases; reaping/requeue is explicit lead/owner command, checks generation and emits an audit event. Recovery never overwrites newer claim. Clock comes from UTC host clock; use single `utc_now`; no network.
- Outbox/lease interaction: dispatch ack and lease generation are independent; claimed-but-unacked is recoverable from board; lease expiry with unacked event requeues same event id for idempotent delivery.

## Safety / boundaries

- No new powers, agents, cells, network, keys, active root/GUI/intake; no change to owner-gated actions or verdict/accept semantics; no weakening of gates. Locking is fail-closed: conflict = error, not silent overwrite. Board schema/read-only behavior remains compatible until an explicit schema migration.
- Remaining slice 2: outbox protocol + lost-wake/recovery tests; slice 3: lease/heartbeat/expiry/reaper tests. Each needs a prereg/lead review before enabling automatic reaping or external delivery.
