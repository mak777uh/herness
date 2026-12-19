# T-367 — Continuity Protocol R0: verified continuation state and handoff (slice 1)

**Verdict: PARTIAL** (herness commit `c09239c6`, `core/continuity.py`). Done: pure read-only `compute_continuation_state` separating reported vs verified, blockers (stale revision, unread comments, stale/held lease generation, unresolved side effects, blocked/rework, unverified completion, missing evidence/limitations), open_work, next_safe_action; 5/5 unit tests. NOT done: integration with ContextApi/ContextPack generation, automatic DB/journal lookup, auto-reaper/agents (explicitly out of scope), UI.

## Implemented (core/continuity.py)
- `compute_continuation_state(task, pack, *, board_revision, task_revision, lease, comments, unresolved_side_effects, reader_id)` → JSON-able dict `{schema: herness.continuity.r0, task_id, reported{status,verdict,done_claim}, verified{has_evidence,verified_ok,acceptance_present}, open_work, blockers[], continuation_ready, next_safe_action, reader_id}`.
- Reported = status done/submitted/verified/accepted + verdict PASS/PARTIAL; verified = verification ok/state passed|verified AND acceptance_record present; done with missing evidence(ref+sha256)/limitations → blockers «missing_evidence»/«missing_limitations».
- Blocker codes: `stale_revision` (pack task_revision != board_revision), `unread_comments` (comment read_by[reader]==False), `stale_lease` / `lease_held` (holder != reader & not expired), `unresolved_side_effects`, `blocked_or_rework`, `unverified_completion`.
- `next_safe_action` ordered deterministic string: refresh_pack_before_any_action → do_not_write_until_lease_resolved → verify_before_accept → unblock_or_rework → read_unread_comments → reconcile_side_effects → inspect_blockers → continue_open_work → nothing_to_continue → collect_context.
- No writes/network/agents/powers; pure function.

## Evidence (lab/tasks/T-367-evidence)
- `unittest-t367.log` — `test_t367_continuity.py`: **5 passed** — reported-done-unverified blocked; verified+evidence+acceptance ready; stale revision/unread/lease/side-effects all detected; clean open-work continuation + comments for other reader don't block; missing evidence+limitations flagged.

## Limitations
- Standalone pure function; not yet wired into core/context_api.py ContextApi.get / ContextPack builder or any CLI (no auto integration). `unresolved_side_effects` and comments/lease are inputs supplied by caller, not discovered automatically.
- No UI/continuity panel; no live CUA; no auto-reaper/agents (explicitly prohibited).
