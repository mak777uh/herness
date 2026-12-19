# INTERACTIVE-SCHEDULER-R0 — T-365 / D-149 / H-015 minimal shadow slice

**Status: PASS tested shadow-only state machine in `core/scheduler_r0.py`; ui_impact=no; no runtime activation, no new workers/agents/network/LLM/external sends; active prod/root untouched.** This is the R0 pure state/selector contract, not a live background scheduler.

## Explicit states (H-015)

`SchedulerPhase` values: `owner_turn`, `owner_waiting_for_answer`, `background_allowed`, `background_slice_running`, `interrupted`, `handoff_required`, `stopped_for_owner_decision`.

`SchedulerState` carries explicit fields: `owner_turn_pending`, `assistant_response_pending`, `background_allowed`, `current_slice_id`, `pending_reply`, `unread_owner_msg`, `owner_presence_known`, `host_confirmed_idle`, `quiet_window_elapsed`, `epoch`, `owner_lease`, `slice_ops_remaining`, `completed_ops`, `ready_tasks`, `free_slot`, `inbox_new`, `claimed_task`, `reason`. Conservative default is `handoff_required`; no mode flags.

## Transitions / rules

- New owner message (`on_owner_message`, with optional message id): sets owner pending/unread/pending_reply immediately, increments `epoch`, revokes active attention lease (generation++), sets background_allowed false. Idle → `owner_turn`; running slice → `interrupted` retaining `current_slice_id` and `completed_ops` (no rollback); stopped_for_owner_decision stays stopped; handoff/unknown resolves to owner_turn because the message is explicit host evidence.
- `begin_assistant_response`: `owner_turn` → `owner_waiting_for_answer` (assistant_response_pending=true, owner_turn_pending=false, pending_reply=true).
- `finish_assistant_response` / `allow_background`: `background_allowed` **only** when `host_confirmed_idle` explicit host signal AND `quiet_window_elapsed` AND `owner_presence_known` AND no pending owner flags AND no active lease AND no current slice; otherwise `handoff_required`. A quiet timer alone is never proof: `host_confirmed_idle=False` + quiet → `handoff_required` / selector reason `timer_not_proof`.
- `begin_background_slice(slice_id, budget)`: legal only from `background_allowed` via `can_start_background`; budget must be 1..=5; sets `background_slice_running` and `current_slice_id`.
- `record_quantum`: only inside a running slice; decrements bounded budget, retains confirmed `completed_ops`; exhausted budget rejects further quantum. `finish_background_slice` rechecks the owner gate and returns `background_allowed` or `handoff_required`.
- `acknowledge_interruption`: safe boundary clears slice id, retains completed ops, yields to `owner_turn`/Reply or safe gate. No new operations while `interrupted`.
- `require_handoff(reason)`: explicit unknown/unsafe hold; `stop_for_owner_decision(reason)` and only explicit `resume_from_owner_decision` leave stopped state (new owner msg while stopped keeps stopped phase and pending epoch).
- `AttentionLease`: fields `holder`, `since`, `ttl_s`, `last_heartbeat`, `generation`; no implicit default TTL; `active(now)` only before `last_heartbeat + ttl_s`; `heartbeat(now, generation)` only current generation and before expiry; `revoke()` sets holder=None and increments generation; old/revoked/expired heartbeat cannot revive. Lease expiry is only a proxy, never sufficient for background without the explicit host signals above.

## One total selector (shadow)

`next_action(state, now, max_triage_items=5) -> IntendedAction` is total over all seven phases and only returns `Reply | Dispatch | TriageBatch | ExecuteQuantum | Listen` (IntendedAction `shadow=True`, `executed=False`):

1. explicit `stopped_for_owner_decision` → Listen (stopped)
2. unknown/handoff_required → Listen (`timer_not_proof` if only timer; else handoff_required)
3. interrupted → Listen (checkpoint required); background_slice_running → Listen (slice running)
4. owner pending / response pending / pending_reply / unread → Reply (pending_reply priority over background work)
5. active owner lease → Listen (owner_present; never background)
6. not `can_start_background` → Listen (background_not_allowed/timer_not_proof)
7. ready_tasks && free_slot → Dispatch (first permitted ready task)
8. inbox_new > 0 → TriageBatch(n=min(max_triage_items, 5, inbox_new))
9. claimed_task → ExecuteQuantum(one quantum)
10. otherwise → Listen (idle).

`ShadowScheduler.decide(now)` appends an `intended_action` record (schema `herness.scheduler.shadow.r1`, phase, epoch, shadow=true, executed=false) to in-memory `intended_history` before returning; it mutates no scheduler state, starts no slice and imports no execution/network modules. `core/scheduler_r0.py` only imports dataclasses/enum/typing.

## Tests / evidence (`lab/tasks/T-365-evidence/`)

- `scheduler-tests.log`: `tests/t365_scheduler_cases.py` **52/52 ok**.
- `contracts-regression.log`: `tests/test_contracts.py` existing suite **2 unrelated pre-existing failures** (loopmod checkout pin W03 / E-0206-E-0207 R19 sealed hash); no existing code changed.
- `py_compile` ok; module imports no subprocess/socket/threading/multiprocessing/os.system/Popen.
- UI untouched (`ui_impact=no`); no active prod/root/deploy.

## Limitations / not claimed

Pure shadow contract only: not wired into `core/task_loop.py`, UI/host/runtime or a persistent scheduler store; in-memory shadow history only; no real slice/worker/LLM/network execution; no fair alternation/aging state yet (deterministic selector priority is dispatch→triage→execute→listen; bounded one-quantum shape only); lease TTL is caller-supplied (no fixed default), owner presence remains a proxy via explicit host signals/lease, unknown→handoff; no new powers/agents/tools; no runtime kill/preemption execution claim beyond tested state transitions.
