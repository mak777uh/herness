# T-366 — Unified Context API R0 (D-146 / H-011 / H-012 / INBOX F-39)

**Status: PASS tested read-only bounded Context API R0; ui_impact=no; no new powers/agents/network/LLM; active prod/root untouched.**

## Implemented

- New `core/context_api.py`:
  - `ContextApi.get(task_id, reader_id, budget)` / `context_get(...)`; `ContextApi.validate(pack)` / `context_validate(...)`; `ContextBudget(max_items=32, max_bytes=64000, max_item_chars=1600)` / dict; structured `ContextApiError` with code+exact repair_hint.
  - `required`: task dict (id/status/etc), goal, acceptance, constraints, dependencies, eligibility with machine `reason_codes` and `priority.not_eligibility=true`; `goal_ancestry=[]` (no goal graph in main backend); unread count/IDs; knowledge ref IDs.
  - **Unread-first**: top-level `unread` rows from existing T-355 `TaskHistoryStore.unread_comments(task_id, reader_id)` with T-371 `source_refs` preserved, `full_ref` links, `text_truncated`; read/self comments excluded; `unread_overflow {total, omitted, link}`.
  - Compact newest-first `history` (max 8, non-unread only), links for full history; explicit T-360 `knowledge_refs` first, optional deterministic `knowledge_suggestions` marked `state=suggested`, never confirmed refs.
  - `legal_moves` with preconditions + reason_codes: comment, link_knowledge, status-aware claim/submit_or_finish/verify_or_continue, acknowledge_unread; claim preconditions mirror existing status/UI/blocker/capacity gates; priority is not eligibility.
  - `snapshot_digest == state_digest`, `freshness`, `revisions` (task digest, board_updated_at, history_revision, knowledge_sha256, refs_revision, bounded unread ID sample + total/digest); `validate` recomputes and marks stale on any critical comment/task/history/knowledge ref change with `repair_hint` to rebuild before claim/action.
  - Strict item+byte budget: `budget_report {used_items, used_bytes, truncated, reasons, omitted}`; `used_bytes` stable final serialized byte count; unread first, then history, explicit refs, suggestions; final hard trim only optional content; no full timeline.
  - Read-only: no receipt/claim/write/send/spawn/LLM.
- `tests/t366_context_api_cases.py`: **31/31 ok**, including 1000 owner comments >1MB F-39 fixture: pack **31,926 bytes <=32,000** with max_items 32/max_bytes 32000/max_item_chars 800, 25 unread included of 1000, overflow+links, clipped text/full_ref, truncated report; byte-budget-only case **11,199 <=12,000**. Also source_refs, knowledge refs/suggestions, eligibility reason_codes, legal moves preconditions, digest/freshness stale+rebuild, errors with repair hints.
- Regressions: `tests/t355_history_cases.py` **35/35**; `tests/t360_knowledge_refs_cases.py` **26/26**; `py_compile` ok. Docs `docs/CONTEXT-API-R0.md`.

## Evidence (`lab/tasks/T-366-evidence/`)

- `context-api-tests.log`, `t355-regression.log`, `t360-regression.log`; summary/result in main commit.

## Limitations

Read-only R0, not wired into `core/task_loop.py`/SubprocessExecutor/dispatcher/UI; existing T-355 pack/gate unchanged; no legacy `taskcomments.json` unread merge (history T-355 is authoritative; links only); goal ancestry empty (no main goal graph); when unread overflows, ack move/IDs cover bounded included page only — consumer must page linked history before claiming/acknowledging omitted IDs; API does not enforce ack gate or write receipts; no CLI; conservative any-change freshness; no new powers/agents/tools/network/LLM; active prod/root untouched.
