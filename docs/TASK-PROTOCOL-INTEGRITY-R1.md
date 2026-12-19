# TASK-PROTOCOL-INTEGRITY-R1 — T-417 reject-path integrity (wide audit F-08/F-09/F-18/F-23/F-29/F-31 + v2 12.1/12.3/12.6/12.12)

**Status: PASS tested minimal protocol slice; ui_impact=no; no new powers/network/keys.** This is not the full organization/UI integration; the durable packet/cancellation contract is a concept module, and loop/dispatcher/UI integration is explicitly left to T-421/T-424 and T-347 coordination.

## Implemented (`core/task_protocol.py`)

- **F-08 full rollback on rejected finish**: finish parses evidence before mutating, snapshots every Task field and `board.updated_at`, wraps the whole mutation in try/except and restores the full snapshot on any validation error. Rejected finish from a `running` task remains `running`; `prereg`, `controls`, UI fields, verdict/evidence/status and `updated_at` are restored exactly.
- **F-23 full rollback on rejected submit**: same full snapshot/restore around submit, with Evidence parsing before the try/mutations; malformed evidence (including `[null]`) raises with the board byte-equivalent to before.
- **F-09 strict `from_dict`**: no `str(None)` coercion. `title`, `goal`, `acceptance`, `created_at`, `id`, `kind`, `status`, `cost`, `ui_impact` must be strings when present; `blocked_by` must be a list of strings (null element rejected); `Evidence.kind/ref` must be strings (`ref=None` rejected); `rc`/`sha256` type-checked; `TaskBoard.from_dict` rejects null/non-string schema/updated_at. Missing optional fields keep old defaults; explicit null is rejected.
- **F-29 `ui_impact=unknown` domain gate**: `next_task()` skips unknown; `claim`, `finish`, `submit`, `verify`, `accept` refuse unknown before mutation; `Task.validate()` rejects unknown in active/closure/staged statuses (blocked/open unknown remain visible for classification/triage). Explicit `yes`/`no` + `ui_note`, and legacy pre-D-136 tasks, remain valid.
- **F-31 rejected visibility + explicit requeue**:
  - `render_worklist` shows a rejected section with id/title, owner, verdict, rejected_at, reason (verification/acceptance note) and the requeue command; `render_agent_state` shows rejected with owner/verdict/reason and requeue path. `next_task`/open list excludes unknown UI tasks.
  - `TaskBoard.requeue_rejected(task_id, actor, note=None, *, now=None)` (aliases `reopen_rejected`, `requeue`) is the explicit rejected→open transition: clears owner/claimed/submitted/finished/verdict/evidence/limitations/reason/question/verification/acceptance/lease fields, keeps task identity/prereg/controls, validates and restores snapshot on error. Direct `submit()` from rejected stays refused (T-347 terminal contract preserved): requeue is an explicit operator step, not silent.
  - CLI: `python bin/task_protocol.py requeue BOARD T-NNN --actor lead|owner [--note ...] [--now UTC]`.
- **F-18 / staged-contract boundary**: `submit→verify→accept` remains intact; direct `finish` after `submit` or `verify` is refused; T-347 25/25 still passes. Legacy `finish()` on active classified tasks remains T-347-compatible (`done`), explicitly documented as legacy—not silently used as a new route. Full `task_loop`/dispatcher/UI `board.complete→completed` re-routing is NOT changed here (ui_impact=no); coordinate T-421/T-347/T-424. No full F-18 closure is claimed.
- **T-417 tests**: `tests/t417_protocol_cases.py` (32 checks; wired into `tests/test_contracts.py`); updated `tests/test_contracts.py::_task` fixture to pre-D-136 legacy (old tests remain valid under the unknown gate).

## Typed durable packet / cancellation concept (`core/task_packet.py`)

- `SubmissionPacket` schema `herness.submission-packet.v1`, strict JSON round-trip: task_id, attempt, parent_intent, idempotency_key, intent/goal/context revisions, base_head/base_dirty, principal/grant_ref, deliverable_digests (`path`,`sha256`), executed_commands (`ref`,`rc`,`count`), journal (`path`,`sha256`,`head`), proof_state, limitations, not_claimed, questions, requested_next_transition (safe exits only). Unknown/missing/null fields fail closed. **Concept only; not wired to TaskBoard/worker/dispatcher.**
- `Cancellation` schema `herness.cancellation.v1`: operation_id, task_id, actor, actor_role (owner|lead), intent_revision, reason, requested_at (UTC); `stales_passport(revision)` marks old passports stale at/before intent revision. **Concept only; state-transition wiring is T-421.**
- Glossary/roles and state route are documented in the report; `ack≠submitted≠verified≠accepted≠integrated≠released`; accepted is not integration/release and no integration/release implementation is claimed. No UI `board.complete` path changed.

## Evidence (`lab/tasks/T-417-evidence/`)

- `t417-red.log` — **before fix**: 7/26 ok, 19 failures across F-08/F-09/F-23/F-29/F-31 (fixtures/method missing for requeue).
- `t417-green.log` — **after fix**: 32/32 ok (rollback snapshots, strict null/types, unknown next/claim/finish, rejected visibility in both projections, requeue object + CLI path, staged non-bypass, packet/cancellation round-trip).
- `t417-regression.log`: T-347 25/25, T-290 12/12, task_scope 20/20; test_contracts T-102/T-125 protocol-related cases pass, but full `tests/test_contracts.py` stops at an unrelated T-157 loopmod R19 pin baseline (6/8) — no full-suite green claim.

## Limitations / not claimed

- Full F-18 loop/dispatcher/docs/UI integration and `board.complete→completed` are not done; T-421/T-424/T-347 own the remaining lifecycle/UI work. Legacy `finish→done` compatibility remains intentionally (T-347), so direct done is documented legacy, not eliminated.
- Requeue does not persist actor/note audit history (only open transition); no cancellation state transition, no passport issuer, no idempotent operation store/lock across processes, no integration/release state, no authenticated principals (F-30).
- No new tools/network/write/shell/keys/LLM/agents; no production/active root/UI changes; ui_impact=no. Heuristic/strict schema rejections may require test/legacy fixtures to declare valid UI/created_at fields.
