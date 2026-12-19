# T-365 — Interactive/background scheduler R0 (explicit owner turn state; D-149 / H-015 / R2 selector shadow)

**Status: PASS tested minimal shadow-only state machine; ui_impact=no; no runtime activation, no new workers/agents/network/LLM/external sends; active prod/root untouched.**

## Implemented

- New `core/scheduler_r0.py` (pure, no execution/network imports):
  - `SchedulerPhase` explicit H-015 states: `owner_turn`, `owner_waiting_for_answer`, `background_allowed`, `background_slice_running`, `interrupted`, `handoff_required`, `stopped_for_owner_decision`;
  - `SchedulerState`: owner_turn_pending, assistant_response_pending, background_allowed, current_slice_id, pending_reply, unread_owner_msg, owner_presence_known, host_confirmed_idle, quiet_window_elapsed, epoch, owner_lease, slice_ops_remaining, completed_ops, ready_tasks/free_slot/inbox_new/claimed_task, reason; default unknown → `handoff_required`;
  - `AttentionLease` (holder/since/ttl_s/last_heartbeat/generation): explicit positive TTL (no implicit default), active only before deadline, heartbeat only current generation before expiry, revoke increments generation; late/revoked/expired hearts cannot revive. Lease expiry is a proxy, never sufficient alone;
  - transitions: `on_owner_message` (pending flags + epoch++ + lease revocation; idle→owner_turn; running slice→interrupted retaining current_slice_id/completed_ops; stopped/handoff boundaries), `begin_assistant_response`, `finish_assistant_response`, `allow_background`, `begin_background_slice`, `record_quantum`, `finish_background_slice`, `acknowledge_interruption`, `require_handoff`, `stop_for_owner_decision`, `resume_from_owner_decision`;
  - background allowed **only** with explicit `host_confirmed_idle` + `quiet_window_elapsed` + `owner_presence_known` + no pending owner flags + no active lease + no slice; quiet timer alone → handoff/timer_not_proof;
  - bounded slice budget 1..5; owner mid-slice → interrupted (no new ops); safe checkpoint clears slice but preserves confirmed completed_ops; stopped only explicit resume; new owner msg while stopped keeps stopped phase;
  - one total selector `next_action` returning `Reply | Dispatch | TriageBatch(n≤5) | ExecuteQuantum | Listen` (IntendedAction always shadow=true, executed=false): pending_reply/owner first, then stopped/handoff/interrupted/running holds, active lease/owner, background gate, Dispatch permitted ready task, TriageBatch bounded, ExecuteQuantum one step, Listen idle;
  - `ShadowScheduler`: `decide(now)` writes `intended_action` record (schema, at, phase, epoch, current_slice_id, shadow=true, executed=false) to in-memory `intended_history` before returning, mutates no state and starts nothing.
- `tests/t365_scheduler_cases.py`: **52/52** assertions covering all seven states, owner message epoch/lease revocation, timer-not-proof, unknown→handoff, lease TTL/generation/late heartbeat, selector priority and bounded TriageBatch n≤5, Dispatch/Triage/ExecuteQuantum/Listen, shadow log/no-execution, slice budget/quantum exhaustion, owner mid-slice interrupt/checkpoint/no rollback, stopped/resume/handoff, selector totality and no execution imports.
- Docs: `docs/INTERACTIVE-SCHEDULER-R0.md`.

## Evidence (`lab/tasks/T-365-evidence/`)

- `scheduler-tests.log` — 52/52 ok (`tests/t365_scheduler_cases.py`).
- `py_compile` ok; `contracts-regression.log` — existing `tests/test_contracts.py` 2 unrelated pre-existing loopmod pin failures (W03 checkout pin / E-0206-E-0207 R19 sealed hash), no existing code changed.
- Main commit adds module/tests/docs/evidence/report.

## Boundaries / limitations

Pure R0 shadow contract only; NOT wired into `core/task_loop.py`, UI/host/runtime or persistent scheduler store; in-memory shadow history only; no actual slice/worker/LLM/network/external send; no fair alternation/aging state yet (selector priority is deterministic Dispatch→Triage→Execute→Listen; only bounded one-quantum shape); TTL caller-supplied (no fixed default); owner presence is a proxy via explicit host signals/lease and unknown→handoff; no new powers/agents/tools; no runtime live CUA; active prod/root untouched.
