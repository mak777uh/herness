# T-394 — UI P1: board multi-file operation idempotency/recovery + stale-lock safety

**Status: PASS (tested local slice, herness-ui-rs commit `600b450`, source `herness-ui/src/board.rs`).** No deploy; local commit only. Toolchain note: repo `rust-toolchain.toml` now pins 1.95.0-msvc whose link.exe is absent on this host, so tests were run with `RUSTUP_TOOLCHAIN=stable-x86_64-pc-windows-gnu` (rustc 1.99.1) — same as used for earlier tasks' build; no toolchain change made by T-394.

## Implemented (board.rs)
- **Lock safety (H-008/F-66)**: `LockGuard` now carries a unique token; `acquire_lock` writes JSON `{pid, token, started_secs, exe}` and fsyncs it. `Drop` removes the lock only if its token still matches (never deletes another writer's lock). Stale reclamation: mtime>15s alone no longer removes a lock — a lock whose PID is alive (Windows `OpenProcess`/`GetExitCodeProcess`, Unix `/proc/<pid>`) is NEVER stolen regardless of age (waits up to 4s then «доска задач занята другим процессом (lock …)»); dead PID reclaim only if older than 15s; old tokenless plain-PID lock reclaimed only if older than 600s. Conservative (may timeout rather than steal a live writer's lock).
- **Atomic writes (F-67)**: `atomic_write_with_sha` — unique tmp name `.name.<pid>.<rand>.<tag>.tmp` via `create_new`, `write_all`, `fsync`, atomic rename, tmp cleanup on failure; used by `write_state` (fixed `tasks.json.tmp` gone), `write_ops`, and `append_line` now `sync_all`s log/archive lines.
- **operation_id idempotency (H-006)**: `OpReceipt {op_id, replayed}`, `new_op_id(kind)`, `locked_op(paths, op_id, kind, f)` records intent/completed in `board-ops.json` (atomic single-file JSON) with kind/op_id/at/counts; replay of a completed op_id short-circuits without touching state/archive/log; same op_id reused for a different kind → Err «уже использован для другой операции». `unfinished_operations()` = recovery probe for intents without completed.
- `clear_completed_for_op`, `clear_all_for_op` (+ existing `clear_completed`/`clear_all` wrappers pass fresh op_id), `delete_archived_op` (+ wrapper): under the lock write intent first, then archive entries carry `"op_id"` (ArchivedTask flatten + op_id), log lines carry `op_id`, already-archived tasks for this op are skipped on recovery, then state written, then completed. Replaying same op returns same count/task and leaves archive/log byte-identical (no duplicate archive lines).

## Evidence (lab/tasks/T-394-evidence; rc/sha256 in result)
- `lib-t394.log` — `cargo test --lib t394_op_and_lock`: **5 passed** — idempotent clear_completed (replay returns 2, archive/log unchanged; new op clears 0; t3 stays; same op_id with different kind rejected; ops file completed); idempotent delete_archived (replay no duplicate archive/log, archive carries op_id); live lock older than 40s not stolen and file still ours, dropped guard removes own lock; fresh dead-PID lock not reclaimed within wait, old >15s dead-PID reclaimed; legacy tokenless lock at 40s not removed, at 900s reclaimed.
- `lib-board.log` — `cargo test --lib board::tests`: **13 passed** (old board tests incl. T-391 recovery tests).
- `lib-board-all.log` — `cargo test --lib board::`: **18 passed, 0 failed**.
- `lib-full.log` — lib full **221 passed / 1 failed** (`a11y::tests::t176_modal…` pre-existing epaint Dropped TexturesDelta).
- `build-bins.log` — `cargo build --bins` rc 0 (gnu toolchain).

## Limitations
- Crash *between* archive append and state write is handled by re-running with the same op_id (archive append skips already-present task, state write completes); if the persisted task already disappeared but no completed marker exists, a fresh call can't know; recovery probe `unfinished_operations()` reports intents. No background recovery daemon.
- `delete_archived_op` replay returns the task from the ops intent record (task serialized into ops on intent); generic `locked_op` replay returns None (only clear ops use it).
- Server-grade cross-host atomicity/DB not added (explicitly out of scope per goal «No universal DB»).
- PID identity uses live-PID check only (conservative; PID reuse could delay reclaim up to timeout, never deletes live lock).
- Tests ran with `TEMP/TMP=target/tmp/t391` and GNU toolchain due to missing MSVC linker for the newly pinned 1.95.0; Windows locking paths compiled and tested under gnu.
- No live GUI/CUA needed for this backend slice; UI status/error text from recovery_required unchanged from T-391.
