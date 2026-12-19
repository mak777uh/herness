# T-443 — N-010 reconciliation audit (slice 1, read-only report)

**Verdict: PARTIAL** (herness commit `8f412c57`, `core/reconcile.py`). Done: read-only reconciliation helper cross-checking board/archive/dispatch/questions/legacy aliases; real report on lab/tasks: board 154 unique IDs (154 tasks), archive 187 unique IDs, questions 53, legacy aliases 53 (legacy-map items task-5→T-201…); issues found only `dispatch_projection_stale` ×4 (projection source_revision 2026-12-19T13:46:16Z vs live 16:53:11Z, source_sha256 mismatch, remaining_open stale 1 vs live open 4, generated_at older than board updated_at). No duplicate IDs, no board/archive ID collisions, no unknown question/alias targets in current state. 3/3 temp tests. NOT done: fixing stale dispatch.json in live tasks dir (would modify active root state; report only), T-432 ID collision crosswalk decision, alias canonicalization of legacy-map into board, registry/executors crosswalk, auto-rebuild.

## Implemented (core/reconcile.py)
- `reconcile(tasks_dir)` → `{schema: herness.reconcile.r0, generated_at, counts{board_tasks,board_unique_ids,archive_tasks,archive_unique_ids,questions,legacy_aliases}, issues[], ok}`.
- Checks: duplicate IDs in board/archive, same ID in board+archive collision, dispatch projection freshness via `core.dispatch_projection.check_projection` (T-438/T-439 stamps), questions referencing unknown task, legacy-map `items[k].task_id` target unknown canonical (T-\d+ only, metadata ignored), alias many-to-one.
- CLI `--tasks-dir --json` exit 0 clean / 1 issues (read-only).

## Evidence (lab/tasks/T-443-evidence)
- `reconcile-real.json` — real read-only report rc1 with 4 stale dispatch issues (counts above).
- `unittest-t443.log` — 3 passed rc0 (clean state with fresh T-438 projection; detects duplicates/collision/unknown question/stale dispatch; alias unknown canonical).
- `py_compile core/reconcile.py` rc0.

## Limitations
- Live stale dispatch.json NOT fixed by this slice (report only; active root not modified): follow-up rebuild via `python -m core.dispatch_projection --rebuild` when allowed.
- T-432 ID collision canonical crosswalk not resolved here (no collision currently detected board vs archive); registry/executors/questions-alias equivalence not fully crosswalked; archived tasks only read, not merged.
