# T-417 — task-protocol reject-path integrity (wide audit F-08/F-09/F-18/F-23/F-29/F-31 + v2 12.1/12.3/12.6/12.12)

**Status: PASS tested minimal protocol slice; ui_impact=no; no new powers/network/keys.** Red tests captured before fixes; not the whole organization / UI integration. T-421/T-347/T-424 own remaining lifecycle/UI integration.

## Implemented (`core/task_protocol.py`, `bin/task_protocol.py`)

- **F-08 finish rollback**: `TaskBoard.finish` parses Evidence before mutation and snapshots **all Task fields + `board.updated_at`**; any validation error restores the full snapshot. A rejected finish from `running` stays `running`; prereg/controls/UI/verdict/evidence/status/updated_at are exactly preserved (test compares full `board.as_dict()`).
- **F-23 submit rollback**: same full snapshot/restore around submit; Evidence parsing happens before the try/mutations. Malformed Evidence (`[null]`) raises with board snapshot unchanged.
- **F-09 strict from_dict**: removed `str(None)`/`str(...)` coercions for typed fields. `title`, `goal`, `acceptance`, `created_at`, `id`, `kind`, `status`, `cost`, `ui_impact` require strings when present; `blocked_by` must be list of strings (null element refused); `Evidence.kind/ref` require strings (`ref=None` refused), rc/sha256 types checked; `TaskBoard.from_dict` refuses null/non-string schema/updated_at.
- **F-29 UI gate**: `next_task` skips `ui_impact=unknown`; `claim`, `finish`, `submit`, `verify`, `accept` refuse unknown before mutation; `Task.validate` rejects unknown in active/closure/staged statuses (open/blocked unknown remain visible for triage). Explicit yes/no + note and pre-D-136 legacy tasks stay valid.
- **F-31 rejected visible/requeue**: WORKLIST and AGENT_STATE now show `rejected` tasks with owner/verdict/rejected_at/reason and requeue command/path; open next excludes unknown. `TaskBoard.requeue_rejected(task_id, actor, note=None, *, now=None)` (aliases `reopen_rejected`, `requeue`) is the explicit rejected→open transition: clears owner/claimed/submitted/finished/verdict/evidence/limitations/reason/question/verification/acceptance/lease fields, keeps identity/prereg/controls, validates with full snapshot restore. Direct `submit()` from rejected stays refused (T-347 terminal contract); CLI `python bin/task_protocol.py requeue BOARD T-NNN --actor lead|owner [--note ...] [--now UTC]` added.
- **F-18/staged boundary**: `submitted`/`verified` cannot be directly finished (test); legacy `finish→done` compatibility remains as T-347 documented (25/25 suite pass). Full task_loop/dispatcher/docs/UI `board.complete→completed` wiring is **not** changed or claimed; T-421/T-347 coordination remains. `tests/test_contracts.py::_task` fixture marked pre-D-136 legacy so accepted protocol tests stay valid.

## Typed durable packet / cancellation concept (`core/task_packet.py`)

- `SubmissionPacket` (`herness.submission-packet.v1`) — strict JSON round-trip contract: task/attempt/parent intent/idempotency key, intent/goal/context revisions, base_head/base_dirty, principal/grant_ref, deliverable digests, executed commands rc/count, journal ref/digest/head, proof_state, limitations/not_claimed/questions, requested_next_transition (safe exits only). Concept module only; not wired to TaskBoard/worker/dispatcher.
- `Cancellation` (`herness.cancellation.v1`) — operation_id, task_id, actor, role owner|lead, intent_revision, reason, requested_at UTC; `stales_passport(revision)` concept. State-transition wiring is T-421.
- Glossary/route: owner (intent/risk), lead (meaning/decomposition), host (identity/claim/durable mechanics), worker (bounded typed packet), verifier (independent), acceptor (authorized), integrator (product change); `ack≠submitted≠verified≠accepted≠integrated≠released`. No new roles/agents/powers.

## Evidence (`lab/tasks/T-417-evidence/`)

- `t417-red.log` — **before fix**: 7/26 ok, 19 failures across F-08/F-09/F-23/F-29/F-31 (requeue method missing).
- `t417-green.log` — **after fix**: **32/32 ok**: full snapshot rollback for finish/submit; null/wrong-type refusal for title/goal/acceptance/created_at/blocked_by/Evidence.ref/kind; unknown next/claim/finish and unchanged board; rejected visible in both projections with reason/owner; requeue method + CLI open path; staged direct finish after submit/verify refused; packet/cancellation round-trip and invalid cases.
- `t417-regression.log`: T-347 25/25, T-290 12/12, task_scope 20/20. `test-contracts.log`: T-102/T-125 now pass; full `tests/test_contracts.py` stops at an unrelated T-157 loopmod R19 pin baseline (6/8) — no full-suite green claim.
- Regressions verified: `tests/t347_acceptance_cases.py` still green (legacy finish compatibility preserved).

## Limitations / not claimed

- Full F-18 loop/dispatcher/docs/UI integration and `board.complete→completed` remain open (ui_impact=no; T-421/T-347/T-424). Legacy finish→done stays documented compatibility, not eliminated; no silent bypass from submitted/verified.
- Requeue does not persist actor/note audit history; no cancellation state transition/passport issuer/idempotent operation store/authenticated principals (F-30); no integrated/released state.
- No new tools/network/write/shell/keys/LLM/agents/production; no full Python manifest/CI claim. Full test_contracts baseline T-157 loopmod pin failure is outside this slice (likely from prior T-403 loopmod change).
