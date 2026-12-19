# T-415 — Coordination fail-closed/CAS/idempotent events/lost-wakeup + task_loop multi-file fault matrix

**Status: PASS tested coordination hardening slice + task_loop fault-injection matrix; ui_impact=no; no new powers; active prod/root untouched.** Coordination is fail-closed/CAS/idempotent; task_loop residual multi-file windows are measured and documented, not claimed atomically fixed.

## Coordination (`core/coordination.py`)

- Corrupt state raises `CoordinationConflict(CONFLICT)` with unique `state.json.quarantine.<UTC>.<digest>` copy when write=True; original state remains intact and retries keep conflict (no empty `seen`/replay).
- `state.json.lock` single-writer lock (O_CREAT|O_EXCL, own-token release) → concurrent sync `CoordinationLocked(LOCKED)` without writes/foreign-lock deletion.
- CAS state write (expected original bytes before replace) → external change during sync `CONFLICT`, no overwrite.
- Commit order events → report → CAS state; seen/revision only after durable events+report. Injected events failure leaves state/report absent; retry returns `new`; report failure leaves state unchanged; deterministic `event_id = ce-<sha256(... )[:24]>` makes event append idempotent (no duplicate lines, conflicting same id = CONFLICT, corrupt event line = CONFLICT).
- Markdown escaping for report subjects/paths/warnings (`](url)`, `**bold**`, `<script>`, backticks, pipes neutralized); result JSON keeps raw data.
- Normal sync result compatibility preserved (`new/changed/files/warnings/state/report`), adds `status/revision/event_ids`; existing tests 6/6.

## task_loop fault matrix (`tests/t415_task_loop_faults.py`)

- `AttemptLog.append` failure: propagates, loop lock released, disk board claimed, no attempts/question file, no false final.
- `QuestionQueue.save` failure before board save: memory rollback/disk claimed, no question file, lock released.
- `TaskBoard.save` failure after question saved: documented partial window — question on disk, board disk claimed; no false final, lock released (F-27 residual).
- `TaskBoard.save` failure after finish: disk claimed/no durable verdict, no false finished, lock released.
- `TaskHistoryStore.save` failure on unread ack: unread remains, disk claimed, no false final, lock released.
- **6/6** matrix tests; task_loop code is not changed/claimed atomic; these are deterministic fault-injection evidence for follow-up.

## Evidence (`lab/tasks/T-415-evidence/`)

- `t415-coordination-tests.log` **16/16**; `existing-coordination.log` **6/6**; `task-loop-fault-matrix.log` **6/6**; `py_compile` ok. Docs `docs/COORDINATION-FAILCLOSED-R1.md`.

## Limitations

Task_loop cross-file transaction/operation IDs/recovery remain unimplemented (matrix exposes windows; only fail-closed no-false-final/lock release is tested). Coordination lock lacks stale-owner heartbeat/recovery; quarantine requires operator resolution; legacy event rows without event_id conflict (no migration). No new powers; ui_impact=no; active prod/root untouched.
