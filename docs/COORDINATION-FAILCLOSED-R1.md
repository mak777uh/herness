# COORDINATION-FAILCLOSED-R1 — T-415 (F-05/F-33 + task_loop F-27 fault matrix)

**Status: PASS tested coordination hardening slice + task_loop fault-injection matrix; ui_impact=no; no new powers; active prod/root untouched.** Coordination is hardened fail-closed/CAS/idempotent; task_loop multi-file windows are measured by matrix (cross-file transaction/operation IDs remain follow-up, not claimed fixed).

## Coordination (`core/coordination.py`)

- **Corrupt state is CONFLICT, never empty**: invalid JSON/schema/seen/revision raises `CoordinationConflict(code="CONFLICT")`; if `write=True`, invalid state is copied to `state.json.quarantine.<UTC>.<digest>` (unique) and original is left intact; retry keeps conflict, never re-sees as new empty.
- **Single-writer lock + CAS**: `state.json.lock` via O_CREAT|O_EXCL owner token; concurrent sync raises `CoordinationLocked(code="LOCKED")`, never overwrites state/report, leaves foreign lock intact; release only own token. State write checks expected original bytes before replace; external changes during sync raise CONFLICT and never overwrite.
- **No lost wakeup / commit order**: events are written first (atomic unique temp+fsync), then report (atomic), then state with CAS; seen/revision commits only after events+report are durable. Injected events failure leaves state/report absent and retry returns the message as new; injected report failure leaves state unchanged and retry re-reports; retries reuse deterministic event IDs and never duplicate event lines. `write=False` remains read-only.
- **Idempotent event IDs**: `event_id = ce-<sha256(herness.coordination.event.v1, kind, path, sha256)[:24]>`; existing event log rows with same id+payload are skipped; conflicting payload raises CONFLICT; corrupt event line raises CONFLICT (no append).
- **Markdown escaping**: report subjects/paths/warnings escape Markdown specials (backslash, backticks, emphasis, brackets/parentheses, HTML, pipes); raw untrusted links/HTML/emphasis do not survive into `COORDINATION.md`. Result JSON subjects remain raw data (escaped only on Markdown output).
- Backward compatible normal sync result keys (`new/changed/files/warnings/state/report`), adds `status`, `revision`, `event_ids`; passes existing coordination tests 6/6.

## task_loop fallback matrix (`tests/t415_task_loop_faults.py`)

Fault injection (monkeypatched stores) at four surfaces:
- `AttemptLog.append` failure: error propagates, lock released, board on disk remains `claimed`, no attempt/question file, no finished.
- `QuestionQueue.save` failure before board save: memory rollback, disk claimed, no question file, lock released.
- `Board.save` failure after question was saved: **documented partial window** — question exists on disk while board on disk is still `claimed`; no false `done`, lock released (F-27 residual).
- `Board.save` failure after finish: disk remains `claimed` with no durable verdict, no false finished, lock released.
- `TaskHistoryStore.save` failure on unread ack: unread remains unread, disk board claimed, no false final, lock released.

These are deterministic fault tests only; no cross-file transaction/operation-ID/recovery implementation is claimed for task_loop. The matrix makes residual windows explicit for follow-up (T-415 minimal slice).

## Evidence (`lab/tasks/T-415-evidence/`)

- `t415-coordination-tests.log` — **16/16 ok**; `existing-coordination.log` — **6/6 ok**; `task-loop-fault-matrix.log` — **6/6 ok**; `py_compile` ok.

## Limitations

- Task_loop multi-file writes remain non-transactional (question/board/attempt/history partial windows exposed; no operation IDs/recovery); matrix asserts fail-closed no-false-final/lock release, not atomic multi-file commit.
- Coordination lock has no stale-owner heartbeat/recovery yet (locked state requires operator cleanup); quarantine requires operator resolution (state remains corrupt by design).
- Existing legacy event rows without `event_id` are rejected as corrupt (fail-closed); no migration in this slice.
- No activation/new powers; ui_impact=no; active prod/root untouched.
