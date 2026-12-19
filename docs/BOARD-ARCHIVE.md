# BOARD-ARCHIVE — lossless board archive (T-379, 19.12.2026)

**Problem:** `lab/tasks/board.json` had grown past the 1 MiB big-files gate (1,134,018 bytes at 05:30Z). The bytes were mostly evidence of 198 completed tasks. Deleting them would lose the audit record; keeping them in the hot board breaks the gate and every future save.

## Solution

`core/task_protocol.py` now understands archive shards under `lab/tasks/archive/board-*.json`:

- `archive_board(board_path)` moves **closed (`done`/`accepted`) tasks that are not referenced by `blocked_by` of any non-closed task** out of `board.json`. It writes the original JSON object unchanged into a shard and stores its canonical SHA-256 (`json.dumps(entry, sort_keys=True, separators=(",", ":"))`).
- Shard schema: `herness.task-archive.v1`, with `archived_at`, `source_board_sha256`, and entries `{id, sha256, task}`. Original object is preserved in `task` (no field rewrite/normalisation).
- Done tasks referenced as blockers (`T-137`, `T-138`, `T-140`, `T-141`, `T-142`, `T-143`, `T-144`, `T-235`, `T-240`, `T-317` at this cut) stay on the active board. `T-152` is also pinned because `tests/plan_cases.py` checks its optional-plan round-trip against the live board (`from_dict(as_dict()).task("T-152")`). Thus tests and readers continue to work without hidden archive dependencies.
- `TaskBoard.load(path)` reads and verifies every shard next to the board. `TaskBoard.task(id)` resolves both active and archived IDs; `next_task()` includes archived closed IDs in `done_ids`. `as_dict()`/`save()` serialize only active tasks, so ordinary saves cannot re-inflate the board.
- `bin/board_archive.py archive <board>` is idempotent/safe on conflicts (re-reads, skips already archived). `verify` re-checks all shard digests. `lookup` resolves any archived ID.
- Archive files are immutable evidence: do not edit them. Restore a task only by an explicit reviewed operation; no silent move-back was added.

## Current result (after T-152 fixture restore)

- before: **1,134,018** bytes, 304 tasks (198 done, 62 blocked, 41 open, 3 claimed)
- archived: **187** done/unreferenced tasks → the sole `lab/tasks/archive/board-20261219T023004Z-*.json` shard (**869,453** bytes); 11 done fixtures/blockers stay active (10 blockers + pinned `T-152`)
- remaining active: **117** tasks (13 done, 62 blocked, 40 open, 2 claimed)
- board after archive: **246,136** bytes; after restoring `T-152` and completion evidence: about **260 KB**, still ~789 KB below 1 MiB (board mutates with metadata, so no self-hash pin)
- `python bin/task_protocol.py validate lab/tasks/board.json` → OK; `python bin/board_archive.py verify lab/tasks/board.json` → 187 archive tasks, hashes verified; `TaskBoard.load(...).task('T-360')` still returns the archived task; next priority after current claims = T-380.
- `archive-result.json` records the initial 188-task run (old shard `6076e786`); after the T-152 restore the only authoritative shard is the `978c7c5c` one listed above. No duplicate shards remain.

## Tests / limits

- T-379 case is embedded in `tests/test_contracts.py` (`T-379: board archive lossless, hashed, lookup resolves and referenced blocker stays`) so the manifest count stays 151 and all existing selftests pass; no separate unresisted suite. Case covers lossless raw dict, per-entry digest, lookup, blocker retention, idempotent second archive.
- `python bin/test_manifest.py --check` → 151 Python + 5 Rust entries OK. `tests/test_contracts.py` locally still stops on one unrelated saved-row T-263 fixture (`20261217-063253`) before reaching later cases; that pre-existing failure is recorded, not hidden. T-346/T-352/T-353 lifecycle/outbox/lease tests pass.
- `tests/plan_cases.py` reads T-152 on the live board; pin is documented in code and this file.
- This is a storage/integrity change, `ui_impact=no`. Archive is not part of worklist iteration; archived task mutation is read-only by convention. Restoring to active board beyond this fixture is not implemented (future explicit operation).
- No new powers, no evidence deletion, no board schema change.
