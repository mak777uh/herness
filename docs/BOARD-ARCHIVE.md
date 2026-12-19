# BOARD-ARCHIVE — lossless board archive (T-379, 19.12.2026)

**Problem:** `lab/tasks/board.json` had grown past the 1 MiB big-files gate (1,134,018 bytes at 05:30Z). The bytes were mostly evidence of 198 completed tasks. Deleting them would lose the audit record; keeping them in the hot board breaks the gate and every future save.

## Solution

`core/task_protocol.py` now understands archive shards under `lab/tasks/archive/board-*.json`:

- `archive_board(board_path)` moves **closed (`done`/`accepted`) tasks that are not referenced by `blocked_by` of any non-closed task** out of `board.json`. It writes the original JSON object unchanged into a shard and stores its canonical SHA-256 (`json.dumps(entry, sort_keys=True, separators=(",", ":"))`).
- Shard schema: `herness.task-archive.v1`, with `archived_at`, `source_board_sha256`, and entries `{id, sha256, task}`. Original object is preserved in `task` (no field rewrite/normalisation).
- A few done tasks referenced as blockers (`T-137`, `T-138`, `T-140`, `T-141`, `T-142`, `T-143`, `T-144`, `T-235`, `T-240`, `T-317` at this cut) **stay in the active board**. Thus blocker closure and all readers continue to work without special cases.
- `TaskBoard.load(path)` reads and verifies every shard next to the board. `TaskBoard.task(id)` resolves both active and archived IDs; `next_task()` includes archived closed IDs in `done_ids`. `as_dict()`/`save()` serialize only active tasks, so ordinary saves cannot re-inflate the board.
- `bin/board_archive.py archive <board>` is idempotent/safe on conflicts (re-reads, skips already archived). `verify` re-checks all shard digests. `lookup` resolves any archived ID.
- Archive files are immutable evidence: do not edit them. Restore a task only by an explicit reviewed operation; no silent move-back was added.

## Current result (19.12.2026, 05:30Z)

- before: **1,134,018** bytes, 304 tasks (198 done, 62 blocked, 41 open, 3 claimed)
- archived: **188** done/unreferenced tasks → `lab/tasks/archive/board-20261219T023004Z-6076e786.json` (**877,165** bytes)
- remaining active: **116** tasks (10 done blockers kept, 62 blocked, 41 open, 3 claimed)
- after: **246,136** bytes; headroom under 1 MiB = **802,440** bytes
- board sha256 after: `584ad1900718a6aa9b4c42447d43120449ad840815cd661cac0b712175e0818b`
- `python bin/task_protocol.py validate lab/tasks/board.json` → OK; `python bin/board_archive.py verify lab/tasks/board.json` → 188 archive tasks, hashes verified; `TaskBoard.load(...).task('T-360')` still returns the archived task; next priority after current claims = T-380.

## Tests / limits

- `python tests/test_t379_board_archive.py` → `ok test_t379_board_archive` (lossless raw dict, per-entry digest, lookup, blocker retention, idempotent second archive).
- `tests/test_contracts.py`: 86/87 pass; one unrelated pre-existing-looking failure in `T-263` saved-row strict projection (`20261217-063253`) — TaskBoard tests all pass. Not hidden; no evidence this archive change touches T-263.
- This is a storage/integrity change, `ui_impact=no`. Archive is not part of worklist iteration; archived task mutation is read-only by convention. The archive carries closed tasks only; restoring to active board is not implemented (future explicit operation).
- No new powers, no evidence deletion, no board schema change.


**Final evidence save (T-379 completion):** the finish operation added its evidence metadata, so the board is **247,677 bytes** after completion (exact hash changes with evidence metadata; no self-hash pin), still ~800 KB below 1 MiB. `archive-result.json` records the immediate-after-archive 246,136 / `584ad190…` snapshot; board.json is intentionally not an evidence file (it mutates on completion).
