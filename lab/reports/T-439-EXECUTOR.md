# T-439 — P1 T-434 follow-up: remaining protocol/dispatch P1 invariants (slice 1)

**Verdict: PARTIAL** (herness commit `c62ee33e`, `core/task_dispatch.py`). Done: integrated T-438 dispatch projection stamping into `core/task_dispatch._write_dispatch_file` — every dispatch write now stamps schema `herness.dispatch-projection.r1`, `source{source_path,source_revision,source_sha256}`, `open==remaining_open==live open count`; `check_projection()` accepts fresh stamped projection. Temp-fixture test dispatch(agents=["tester"], write=True) → dispatch.json stamped and fresh 1/1 pass. NOT done: other T-434 P1 invariants (FAIL precondition semantics, watcher idempotency ref+SHA, archive ID collision, run_id/attempt identity, unread-first, requeue actor+append-only verification, evidence digests regeneration) — out of this small slice; N-PY-02 claim blocker guard unchanged.

## Implemented
- `_write_dispatch_file(path,result)` reads sibling `board.json` via `board_stamp()`; adds `schema`, `source`, sets `open`/`remaining_open` to actual live open count (so consistency invariant holds); stamping wrapped best-effort (if board unreadable, original result preserved).
- Integration reuses `core.dispatch_projection.SCHEMA/board_stamp`; no changes to claim planning/outbox append order (board commit → outbox → dispatch.json stays).

## Evidence (lab/tasks/T-439-evidence)
- `unittest-t439.log` — `test_t439_dispatch_stamp.py`: 1 passed rc0 (temp board herness.tasks.v1 with one open task; dispatch(write=True) writes dispatch.json with schema r1, source present, open==remaining_open; `check_projection` fresh=True).
- `py_compile core/task_dispatch.py` rc0.

## Limitations
- Only dispatch projection stamping invariant integrated; remaining 7 P1 invariants from title not implemented in this slice (honest PARTIAL).
- Test asserts fixture accepted by TaskBoard.load; real dispatcher behavior otherwise unchanged (claims quota/assignment planning untouched).
