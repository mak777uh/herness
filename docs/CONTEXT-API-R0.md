# CONTEXT-API-R0 — T-366 / D-146 / H-011 / H-012 / F-39

**Status: PASS tested read-only bounded Context API R0; ui_impact=no; no new powers/agents/network/LLM; active prod/root untouched.** `core/context_api.py` reads existing TaskBoard, T-355 history/unread receipts, T-360 knowledge refs; it does not write receipts, claim, send, spawn or run a model.

## API

`ContextApi(board_path, history_path=..., comments_path=..., knowledge_path=..., refs_path=...)`
`context_get(task_id, reader_id, budget=None, *, board_path, history_path=None, comments_path=None, knowledge_path=None, refs_path=None, at=None) -> dict`
`context_validate(pack, *, board_path, ..., reader_id=None) -> {"fresh": bool, "reason_codes": [...], "repair_hint": "..."}`

`budget`: `ContextBudget(max_items=32, max_bytes=64000, max_item_chars=1600)` or dict; invalid budgets raise `ContextApiError(code="invalid_budget", repair_hint=...)`; too-small envelope raises `budget_too_small` with repair hint.

## ContextPack shape (`schema="herness.context.r0.v1"`)

- `task_id`, `reader_id`, `generated_at`, `budget`, `budget_report {used_items, used_bytes, truncated, reasons, omitted}`; `used_bytes` is the final serialized compact JSON byte size (stable measurement).
- `required`: full `task` dict, `goal`, `acceptance`, `goal_ancestry` (empty list: main board has no goal graph), `constraints {blocked_by, ui_impact, ui_note}`, `dependencies [{id,status}]`, `eligibility {eligible_for_claim, reason_codes, priority{..., not_eligibility:true}, capacity}`, `unread_comment_ids`, `unread_count`, `knowledge_ref_ids`.
- **unread-first** top-level `unread` rows: `id,kind,author,at,object_id,source,text,text_truncated,source_refs,full_ref`; T-371 `source_refs` preserved verbatim; only `TaskHistoryStore.unread_comments(task_id, reader_id)` (not read, not self); `unread_comment_ids`, `unread_overflow {total, omitted, link}`.
- `history`: compact newest-first non-unread entries (at most 8 per pack and within budget), `text_truncated`, `source_refs`, `full_ref`; `history_total`, `history_omitted`, `links.history` for full timeline. No full history in prompt.
- `knowledge_refs`: T-360 confirmed explicit refs first (`source=explicit|note_ref`); `knowledge_suggestions`: deterministic suggestions only, marked `state=suggested`, never in confirmed refs; totals/omitted.
- `links`: `history, comments, knowledge, knowledge_refs, task` full references; F-39 overflow is always linked, not lost (stores unchanged).
- `legal_moves`: list of `{move, preconditions, reason_codes, effect}` with `comment`, `link_knowledge`, status-appropriate `claim`/`submit_or_finish`/`verify_or_continue`, and `acknowledge_unread` (requires current included unread IDs). Eligibility is deterministic code from existing task/board gates (status open, UI decision known, no open question, blockers closed, reader active cap) and priority is explicitly `not_eligibility` — no parallel eligibility engine.
- `snapshot_digest == state_digest`, `freshness {snapshot_digest, generated_at}`, `revisions {task digest, board_updated_at, history_revision, knowledge_sha256, refs_revision, refs_updated_at, unread_comment_ids[bounded sample], unread_comment_ids_truncated/total/digest}`. Digest covers full task dict, board updated_at, history revision+entry ids, full unread ids, knowledge file sha, refs revision (bounded sample only for output; digest covers all).
- `context_validate`: recomputes current snapshot; any changed task/board/history revision/unread ids/knowledge sha/refs revision is stale (`fresh=False`, `reason_codes changed:*`, exact `repair_hint` to rebuild `context.get` before claim/action). Receipts are not written by this API; T-355 ack gate remains the only receipts mechanism.

## F-39 bound

Test creates 1000 owner comments (~1.2MB history file) and asks `context.get(..., budget={max_items:32,max_bytes:32000,max_item_chars:800})`: serialized pack **31,926 bytes <= 32,000**, 25 unread included (first IDs in order) of 1000, overflow `{total:1000, omitted:..., link:...}`, long text clipped with `full_ref`, `budget_report.truncated=true`, omitted reasons; second byte-budget-only case **11,199 <= 12,000**. No full history list; links+overflow preserve access. **Limitation:** when unread overflows, `unread_comment_ids`/`acknowledge_unread` cover only the included bounded page; consumer must page the linked history before claiming/acknowledging omitted unread IDs (this read-only R0 does not enforce ack gate for omitted ids or write receipts).

## Tests / evidence (`lab/tasks/T-366-evidence/`)

- `context-api-tests.log`: `tests/t366_context_api_cases.py` **31/31 ok** (required/unread/source_refs, knowledge explicit/suggestions, eligibility reason codes/priority≠eligibility, legal moves preconditions, digest/revisions/freshness stale+repair, structured errors, F-39 1000 >1MB item+byte bounds, text clip/full_ref, used_bytes equality).
- `t355-regression.log`: **35/35 ok**; `t360-regression.log`: **26/26 ok**; `py_compile` ok. No existing modules changed.

## Limitations

Read-only R0 only; **not wired** into `core/task_loop.py`, `SubprocessExecutor`, dispatcher or UI; existing T-355/T-350 `build_context_pack` unchanged; no legacy `taskcomments.json` unread/legacy merge (links only; T-355 history is authoritative); no goal graph adjacency (ancestry empty); bounded unread page ack limitation above; no write/ack receipt API, no CLI in this slice; digest/freshness conservative (any change invalidates, no selective critical ranking yet); no new powers/agents/tools/network/LLM; ui_impact=no; active prod/root untouched.
