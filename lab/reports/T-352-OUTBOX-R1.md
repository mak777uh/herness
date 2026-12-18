# T-352 / T-346 slice 2 — transactional claim + append-only dispatch outbox

**Status: PASS design + smallest tested slice; lead review requested. Slice 3 (lease/heartbeat/expiry) was not started.** No automatic delivery, LLM/agent launch, network, new powers, Task schema change or D-136/T-347 gate change. `ui_impact=no`.

## Design

The board remains the source of truth; `dispatch.json` is a projection only. Default outbox: sibling `<board-stem>.outbox.jsonl` (e.g. lab/tasks/board.outbox.jsonl), overridable with `--outbox` / `outbox_path`. Append-only JSONL, schema `herness.taskdispatch.outbox.v1`:

- `claim.dispatch` record: `schema, kind, event_id, task_id, owner, claimed_at, message`. `event_id = evt-sha256("herness.taskdispatch.claim.v1\n"+task_id+"\n"+owner+"\n"+claimed_at)` — deterministic; no UUID/time randomness. Message is the same prompt the dispatcher already returned.
- `claim.ack` record: `schema, kind, event_id, ack_id, by, acked_at, note`; `ack_id = ack-<event_id>`; at most one ack per event.
- Strict loader rejects unknown fields, bad kinds, duplicate events/acks, ack before event and non-deterministic event ids (fail-closed).

Commit protocol (`core/task_dispatch.py`): with `write=True`, hold the board interprocess lock (`_board_lock`); load/validate board; compute claims with the existing D-136 filtering/T-347 status semantics; `TaskBoard.save_locked(path)` (same digest conflict check and atomic replace as `save`/`mutate`, without re-acquiring the non-reentrant lock); append deterministic events under the outbox lock; write `dispatch.json` atomically. Crash windows:

1. **Before board commit** — board open, no outbox event (no phantom claim/dispatch).
2. **After board commit, before outbox append** — board claimed; read-only probe reports `missing_events`; explicit `task_outbox.py repair --apply` appends only the deterministic missing events, leaves board untouched, idempotent.
3. **After outbox append, before dispatch.json** — probe reports `pending_delivery`; `deliver` reads the outbox, so no lost wake.

This is an "equivalent transactional" protocol: board and outbox are not one filesystem atomic transaction, but every claim has a deterministic derivable event and every intermediate crash state is observable, non-destructive and explicitly repairable without editing the board or sending messages.

## Deliverables

- core/task_outbox.py: outbox model/loader (append-only JSONL), deterministic event/ack ids, idempotent `append_event`/`append_ack`/`deliver`, `recovery_probe` (read-only), `repair_missing_events` (explicit append-only repair).
- `core/task_dispatch.py`: dispatch under board lock; board save → outbox append → dispatch.json projection order; new optional `outbox_path`; event_id added to written assignments.
- `core/task_protocol.py`: `TaskBoard.save_locked` extracted from `save`; public `save` remains identical (lock + conflict + atomic write); no Task field/schema changes.
- bin/task_outbox.py: `probe`, `pending`, `deliver`, `ack`, `repair` (`--apply` optional); read-only commands do not write; no send/agent/LLM.
- `bin/task_dispatch.py`: `--outbox` optional; existing CLI/default behavior preserved.
- `docs/TASK-LIFECYCLE-RELIABILITY.md`: slice 2 implementation/protocol/limits; slice 3 remains design-only.

## Tests / evidence (lab/tasks/T-352-evidence/)

- tests/t352_outbox_cases.py **22/22**: deterministic ids/messages; read-only probe; duplicate delivery byte-identical; repeated ack same/no new line; duplicate event no-op and conflicting payload rejected; crash after board commit before outbox (missing→repair→deliver/ack); lost wake after outbox before dispatch.json (pending→deliver/ack); crash before board commit (no phantom); stale writer conflict; strict parser; CLI probe/deliver/ack exit semantics; D-136 gate; Task schema unchanged. Log `t352-outbox-cases.log`; wrapped in `tests/test_contracts.py`.
- Regression: T-346 lifecycle **8/8**, T-347 acceptance **25/25**, existing T-125 dispatch case passes; logs `t346-regression.log`, `t347-regression.log`. Local full `test_contracts.py` stops at unrelated local T-263 saved-row artifact (`test-contracts.log`); T-125/T-352 wrappers pass individually.
- `python -m py_compile` not needed beyond execution; all scripts stdlib-only.

## Limitations / boundaries

- Not one atomic multi-file rename: the equivalent protocol relies on deterministic derivation + read-only probe + explicit repair. No outbox auto-delivery or ack automation; lead keeps existing send_message path. No production board/outbox mutated by tests; no UI changes; no lease/heartbeat/expiry (slice 3 separate); no new agents/LLM/network/powers. QF-hold T-317 NO-GO, T-318 blocked unchanged.
