"""T-365: shadow tests for explicit interactive/background scheduler R0."""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.scheduler_r0 import (  # noqa: E402
    ActionKind, AttentionLease, SchedulerError, SchedulerPhase, SchedulerState,
    ShadowScheduler, TRIAGE_BATCH_MAX, acknowledge_interruption, allow_background,
    begin_assistant_response, begin_background_slice, can_start_background,
    finish_assistant_response, finish_background_slice, new_owner_lease,
    next_action, on_owner_message, record_quantum, require_handoff,
    resume_from_owner_decision, stop_for_owner_decision,
)

CASES = []


def check(name, ok):
    CASES.append((name, bool(ok)))


def raises(fn, exc=SchedulerError):
    try:
        fn()
    except exc:
        return True
    return False


def idle_ready(**overrides):
    base = SchedulerState(
        phase=SchedulerPhase.BACKGROUND_ALLOWED,
        background_allowed=True,
        owner_presence_known=True,
        host_confirmed_idle=True,
        quiet_window_elapsed=True,
        ready_tasks=("T-1",),
        free_slot=True,
        inbox_new=2,
        claimed_task="T-2",
        epoch=4,
    )
    return replace(base, **overrides)


# 1. The seven explicit H-015 names are the enum values.
required = {
    "owner_turn", "owner_waiting_for_answer", "background_allowed",
    "background_slice_running", "interrupted", "handoff_required",
    "stopped_for_owner_decision",
}
check("seven explicit H-015 phase names", {p.value for p in SchedulerPhase} == required)

# 2. Unknown default is conservative handoff, never background.
unknown = SchedulerState()
check("default state is handoff, background false",
      unknown.phase == SchedulerPhase.HANDOFF_REQUIRED and not unknown.background_allowed
      and not unknown.owner_presence_known)
a = next_action(unknown, 100.0)
check("unknown state selects Listen/handoff_required (no dispatch)",
      a.kind == ActionKind.LISTEN and a.reason == "handoff_required" and a.shadow and not a.executed)
check("cannot start background from unknown", not can_start_background(unknown, 100.0))

# 3. Owner message immediately pending, epoch++, old lease revoked at boundary.
lease = new_owner_lease(0.0, 120.0, generation=1)
state = idle_ready(owner_lease=lease)
a = next_action(state, 10.0)
check("active lease alone blocks background (Listen owner_present)",
      a.kind == ActionKind.LISTEN and a.reason == "owner_present" and not can_start_background(state, 10.0))
revoked_state = on_owner_message(state, 10.0, "m-1")
check("owner message increments epoch and revokes lease",
      revoked_state.epoch == 5 and revoked_state.owner_lease is not None
      and revoked_state.owner_lease.holder is None
      and revoked_state.owner_lease.generation == 2)
check("owner message sets owner_turn pending/pending_reply/unread and no background",
      revoked_state.phase == SchedulerPhase.OWNER_TURN
      and revoked_state.owner_turn_pending and revoked_state.pending_reply
      and revoked_state.unread_owner_msg and not revoked_state.background_allowed
      and not can_start_background(revoked_state, 10.0))
check("late heartbeat with revoked generation cannot revive",
      not revoked_state.owner_lease.heartbeat(11.0, 1)
      and not revoked_state.owner_lease.heartbeat(11.0, 2)
      and not revoked_state.owner_lease.active(11.0))
check("owner pending Reply has priority over Dispatch/Triage",
      next_action(revoked_state, 10.0).kind == ActionKind.REPLY and
      next_action(revoked_state, 10.0).reason == "pending_reply")

# 4. Assistant response pending; timer alone is not proof of absence.
waiting = begin_assistant_response(revoked_state)
check("owner_waiting_for_answer has response pending and Reply",
      waiting.phase == SchedulerPhase.OWNER_WAITING_FOR_ANSWER
      and waiting.assistant_response_pending and not waiting.owner_turn_pending
      and waiting.pending_reply and next_action(waiting, 11.0).kind == ActionKind.REPLY)
timer_only = finish_assistant_response(
    waiting, 12.0, host_confirmed_idle=False, quiet_window_elapsed=True)
check("quiet timer without host_confirmed_idle -> handoff/listen",
      timer_only.phase == SchedulerPhase.HANDOFF_REQUIRED
      and not timer_only.background_allowed and not can_start_background(timer_only, 12.0)
      and next_action(timer_only, 12.0).reason == "timer_not_proof")
timer_only2 = allow_background(
    timer_only, 13.0, host_confirmed_idle=False, quiet_window_elapsed=True)
check("timer alone still cannot authorize background",
      timer_only2.phase == SchedulerPhase.HANDOFF_REQUIRED
      and not timer_only2.background_allowed
      and next_action(timer_only2, 13.0).kind == ActionKind.LISTEN)
no_quiet = allow_background(
    timer_only, 14.0, host_confirmed_idle=True, quiet_window_elapsed=False)
check("host idle without quiet window is still not background_allowed",
      no_quiet.phase == SchedulerPhase.HANDOFF_REQUIRED
      and not no_quiet.background_allowed and not can_start_background(no_quiet, 14.0))
allowed = allow_background(
    no_quiet, 15.0, host_confirmed_idle=True, quiet_window_elapsed=True)
check("host-confirmed idle + quiet window -> background_allowed",
      allowed.phase == SchedulerPhase.BACKGROUND_ALLOWED and allowed.background_allowed
      and can_start_background(allowed, 15.0)
      and next_action(allowed, 15.0).kind == ActionKind.DISPATCH)
unknown_presence = allow_background(
    allowed, 16.0, host_confirmed_idle=True, quiet_window_elapsed=True,
    owner_presence_known=False)
check("unknown owner presence -> handoff, no background",
      unknown_presence.phase == SchedulerPhase.HANDOFF_REQUIRED
      and not unknown_presence.background_allowed
      and not can_start_background(unknown_presence, 16.0))

# 5. Lease TTL/generation semantics: explicit TTL required, late heartbeat rejected.
l = new_owner_lease(0.0, 10.0, generation=3)
check("lease active before deadline, expired at deadline",
      l.active(9.99) and not l.active(10.0))
check("current generation heartbeat extends before expiry",
      l.heartbeat(9.0, 3) and l.last_heartbeat == 9.0 and l.active(18.9))
check("old generation heartbeat rejected",
      not l.heartbeat(10.0, 2) and l.last_heartbeat == 9.0)
expired_before = l.last_heartbeat
check("expired heartbeat rejected and never revives",
      not l.heartbeat(25.0, 3) and l.last_heartbeat == expired_before and not l.active(25.0))
rev = l.revoke()
check("revoked lease holder none and old generation heartbeat rejected",
      rev.holder is None and not rev.heartbeat(11.0, 3) and not rev.active(11.0))
check("TTL must be explicit positive", raises(lambda: new_owner_lease(0.0, 0.0))
      and raises(lambda: new_owner_lease(0.0, -1.0)))
active_lease_blocked = allow_background(
    idle_ready(), 10.0, host_confirmed_idle=True, quiet_window_elapsed=True)
# allow_background with idle_ready has no lease; then attach active lease:
with_lease = replace(active_lease_blocked, owner_lease=new_owner_lease(10.0, 120.0, 5))
check("active lease revokes background_allowed even when host flags present",
      with_lease.phase == SchedulerPhase.BACKGROUND_ALLOWED
      and not can_start_background(with_lease, 11.0)
      and next_action(with_lease, 11.0).kind == ActionKind.LISTEN)

# 6. Total selector priority and bounded action shapes.
base = idle_ready(ready_tasks=("T-1",), free_slot=True, inbox_new=12, claimed_task="T-2")
check("Dispatch first when permitted ready task and free slot",
      next_action(base, 1.0).kind == ActionKind.DISPATCH
      and next_action(base, 1.0).task_id == "T-1")
no_slot = replace(base, free_slot=False)
triage = next_action(no_slot, 1.0)
check("TriageBatch after no free slot and batch capped at 5",
      triage.kind == ActionKind.TRIAGE_BATCH and triage.n == TRIAGE_BATCH_MAX == 5)
custom_triage = next_action(no_slot, 1.0, max_triage_items=3)
check("TriageBatch honors smaller configured max", custom_triage.n == 3)
no_ready = replace(no_slot, ready_tasks=())
triage2 = next_action(no_ready, 1.0)
check("TriageBatch when no ready task", triage2.kind == ActionKind.TRIAGE_BATCH and triage2.n == 5)
execute = next_action(replace(no_ready, inbox_new=0), 1.0)
check("ExecuteQuantum claimed task when no dispatch/triage",
      execute.kind == ActionKind.EXECUTE_QUANTUM and execute.task_id == "T-2")
listen = next_action(replace(no_ready, inbox_new=0, claimed_task=None), 1.0)
check("Listen when no work", listen.kind == ActionKind.LISTEN
      and listen.reason == "idle" and listen.shadow and not listen.executed)
check("Reply beats Dispatch when response pending",
      next_action(replace(base, assistant_response_pending=True), 1.0).kind == ActionKind.REPLY)
check("Reply beats Dispatch when unread owner msg",
      next_action(replace(base, unread_owner_msg=True), 1.0).kind == ActionKind.REPLY)

# 7. Bounded slice + shadow-only logging; shadow state is not mutated.
shadow = ShadowScheduler(idle_ready(epoch=7), max_triage_items=5)
intent = shadow.decide(1.0)
check("shadow logs intended_action before any action and does not execute",
      intent.kind == ActionKind.DISPATCH and shadow.state.phase == SchedulerPhase.BACKGROUND_ALLOWED
      and len(shadow.intended_history) == 1
      and shadow.intended_history[0]["intended_action"]["kind"] == "Dispatch"
      and shadow.intended_history[0]["shadow"] is True
      and shadow.intended_history[0]["executed"] is False
      and shadow.intended_history[0]["epoch"] == 7
      and intent.shadow is True and intent.executed is False)
second = shadow.decide(2.0)
check("shadow decision is deterministic/repeatable without starting work",
      second == intent and shadow.state.current_slice_id is None
      and len(shadow.intended_history) == 2)
slice1 = begin_background_slice(shadow.state, 3.0, "slice-1", budget=2)
check("bounded slice starts only after allowed gate",
      slice1.phase == SchedulerPhase.BACKGROUND_SLICE_RUNNING
      and slice1.current_slice_id == "slice-1" and slice1.slice_ops_remaining == 2
      and not slice1.background_allowed and not can_start_background(slice1, 3.0)
      and next_action(slice1, 3.0).kind == ActionKind.LISTEN
      and next_action(slice1, 3.0).reason == "background_slice_running")
check("cannot start second slice while running",
      raises(lambda: begin_background_slice(slice1, 3.5, "slice-2"))
      and raises(lambda: begin_background_slice(idle_ready(), 3.5, "slice-x", budget=0))
      and raises(lambda: begin_background_slice(idle_ready(), 3.5, "slice-x", budget=6))
      and raises(lambda: begin_background_slice(idle_ready(), 3.5, "")))
q1 = record_quantum(slice1, "op-a")
check("quantum decrements budget and retains completed op", q1.slice_ops_remaining == 1
      and q1.completed_ops == ("op-a",) and q1.current_slice_id == "slice-1")
q2 = record_quantum(q1, "op-b")
check("slice budget ends at zero and further quantum rejected",
      q2.slice_ops_remaining == 0 and q2.completed_ops == ("op-a", "op-b")
      and raises(lambda: record_quantum(q2, "op-c")))
finished = finish_background_slice(
    q2, 4.0, host_confirmed_idle=True, quiet_window_elapsed=True)
check("slice finishes bounded and rechecks owner gate",
      finished.phase == SchedulerPhase.BACKGROUND_ALLOWED and finished.current_slice_id is None
      and finished.background_allowed and finished.completed_ops == ("op-a", "op-b"))
finished_hold = finish_background_slice(
    q2, 4.0, host_confirmed_idle=False, quiet_window_elapsed=True)
check("slice finish without host idle holds, never auto-background",
      finished_hold.phase == SchedulerPhase.HANDOFF_REQUIRED
      and not finished_hold.background_allowed and not can_start_background(finished_hold, 4.0))

# 8. Owner message mid-slice -> interrupted, checkpoint, no rollback, no new ops.
running = begin_background_slice(allowed, 20.0, "slice-9", budget=3)
running = record_quantum(running, "confirmed-op")
interrupted = on_owner_message(running, 21.0, "owner-mid")
check("owner mid-slice -> interrupted with epoch++/lease revoked and kept slice",
      interrupted.phase == SchedulerPhase.INTERRUPTED
      and interrupted.current_slice_id == "slice-9"
      and interrupted.epoch == running.epoch + 1
      and interrupted.owner_turn_pending and interrupted.pending_reply
      and interrupted.unread_owner_msg and not interrupted.background_allowed
      and interrupted.completed_ops == ("confirmed-op",))
check("interrupted holds new operations until safe boundary",
      next_action(interrupted, 21.5).kind == ActionKind.LISTEN
      and next_action(interrupted, 21.5).reason == "interrupted_checkpoint_required"
      and not can_start_background(interrupted, 21.5)
      and raises(lambda: begin_background_slice(interrupted, 21.5, "slice-new"))
      and raises(lambda: record_quantum(interrupted, "too-early")))
acked = acknowledge_interruption(interrupted, 22.0)
check("safe boundary clears slice, preserves confirmed op, yields to owner Turn",
      acked.phase == SchedulerPhase.OWNER_TURN and acked.current_slice_id is None
      and acked.completed_ops == ("confirmed-op",) and acked.owner_turn_pending
      and next_action(acked, 22.0).kind == ActionKind.REPLY
      and not can_start_background(acked, 22.0))

# 9. Stopped-for-owner-decision is explicit; new owner message does not auto-run.
stopped = stop_for_owner_decision(idle_ready(epoch=9), "owner stop")
check("stopped_for_owner_decision holds and block background",
      stopped.phase == SchedulerPhase.STOPPED_FOR_OWNER_DECISION
      and not stopped.background_allowed and stopped.current_slice_id is None
      and next_action(stopped, 30.0).kind == ActionKind.LISTEN
      and next_action(stopped, 30.0).reason == "stopped_for_owner_decision"
      and not can_start_background(stopped, 30.0)
      and raises(lambda: begin_background_slice(stopped, 30.0, "slice-z")))
stopped_msg = on_owner_message(stopped, 31.0, "decision-msg")
check("owner msg while stopped keeps stopped phase and pending epoch",
      stopped_msg.phase == SchedulerPhase.STOPPED_FOR_OWNER_DECISION
      and stopped_msg.epoch == 10 and stopped_msg.owner_turn_pending
      and next_action(stopped_msg, 31.0).kind == ActionKind.LISTEN
      and next_action(stopped_msg, 31.0).reason == "stopped_for_owner_decision")
resumed_pending = resume_from_owner_decision(stopped_msg, 32.0)
check("explicit resume with pending owner goes to owner_turn, not background",
      resumed_pending.phase == SchedulerPhase.OWNER_TURN
      and next_action(resumed_pending, 32.0).kind == ActionKind.REPLY
      and not can_start_background(resumed_pending, 32.0))
resumed_idle = resume_from_owner_decision(
    stopped, 33.0, host_confirmed_idle=True, quiet_window_elapsed=True)
check("explicit resume with confirmed idle allows background again",
      resumed_idle.phase == SchedulerPhase.BACKGROUND_ALLOWED
      and resumed_idle.background_allowed and can_start_background(resumed_idle, 33.0))
check("resume only from stopped", raises(lambda: resume_from_owner_decision(idle_ready(), 1.0)))

# 10. Handoff required: unknown/unsafe, owner message resolves it explicitly.
handoff = require_handoff(idle_ready(), "unsafe_unknown")
check("handoff_required listens/no background",
      handoff.phase == SchedulerPhase.HANDOFF_REQUIRED and not handoff.background_allowed
      and next_action(handoff, 40.0).kind == ActionKind.LISTEN
      and next_action(handoff, 40.0).reason == "handoff_required"
      and not can_start_background(handoff, 40.0))
resolved = on_owner_message(handoff, 41.0, "owner-present")
check("owner message resolves handoff to owner_turn/Reply",
      resolved.phase == SchedulerPhase.OWNER_TURN
      and next_action(resolved, 41.0).kind == ActionKind.REPLY)
check("unknown presence stays handoff", not can_start_background(
    allow_background(idle_ready(), 42.0, host_confirmed_idle=True,
                     quiet_window_elapsed=True, owner_presence_known=False), 42.0))

# 11. Total selector over all seven phases returns one of the five actions.
phase_states = {
    SchedulerPhase.OWNER_TURN: on_owner_message(idle_ready(), 1.0, "m"),
    SchedulerPhase.OWNER_WAITING_FOR_ANSWER: begin_assistant_response(
        on_owner_message(idle_ready(), 1.0, "m")),
    SchedulerPhase.BACKGROUND_ALLOWED: idle_ready(),
    SchedulerPhase.BACKGROUND_SLICE_RUNNING: begin_background_slice(
        idle_ready(), 1.0, "slice-mat", budget=1),
    SchedulerPhase.INTERRUPTED: on_owner_message(
        begin_background_slice(idle_ready(), 1.0, "slice-mat", budget=1), 2.0, "m"),
    SchedulerPhase.HANDOFF_REQUIRED: SchedulerState(),
    SchedulerPhase.STOPPED_FOR_OWNER_DECISION: stop_for_owner_decision(idle_ready()),
}
ok_total = True
allowed_kinds = {ActionKind.REPLY, ActionKind.DISPATCH, ActionKind.TRIAGE_BATCH,
                 ActionKind.EXECUTE_QUANTUM, ActionKind.LISTEN}
for phase, st in phase_states.items():
    try:
        act = next_action(st, 5.0)
    except Exception:
        ok_total = False
        continue
    ok_total = ok_total and st.phase == phase and act.kind in allowed_kinds \
        and act.shadow and not act.executed and act.state == phase.value
    if act.kind == ActionKind.TRIAGE_BATCH:
        ok_total = ok_total and 1 <= act.n <= TRIAGE_BATCH_MAX
check("total selector covers all 7 phases with allowed shadow action", ok_total)

# 12. shadow log serializable; no execution primitives imported.
shadow2 = ShadowScheduler(idle_ready(epoch=1))
shadow2.decide(0.5)
rec = shadow2.intended_history[0]
encoded = json.dumps(rec, ensure_ascii=False)
check("shadow record JSON has intended_action/executed false/epoch",
      '"intended_action"' in encoded and '"executed": false' in encoded
      and rec["epoch"] == 1 and rec["phase"] == "background_allowed")
source = (ROOT / "core" / "scheduler_r0.py").read_text(encoding="utf-8")
check("shadow module imports no execution/network modules",
      "import subprocess" not in source and "import socket" not in source
      and "import threading" not in source and "import multiprocessing" not in source
      and "os.system" not in source and "Popen" not in source)

failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-365 scheduler R0 shadow: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
