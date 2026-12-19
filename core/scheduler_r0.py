"""T-365 / D-149 / H-015: explicit interactive/background scheduler R0.

This is a pure, total state machine plus total selector and shadow logging.
It does not start slices, workers, subprocesses, network calls, LLMs or
external sends; callers choose whether/when to act on an IntendedAction.
Owner presence is an explicit host signal (owner_turn_pending / lease /
host_confirmed_idle), never inferred from a timer alone.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from typing import Any


SCHEMA = "herness.scheduler.r0.v1"
STATE_SCHEMA = "herness.scheduler.state.r1"
SHADOW_SCHEMA = "herness.scheduler.shadow.r1"
TRIAGE_BATCH_MAX = 5
SHADOW_ONLY = True


class SchedulerError(ValueError):
    """Invalid explicit state transition or attention lease operation."""


class SchedulerPhase(str, Enum):
    OWNER_TURN = "owner_turn"
    OWNER_WAITING_FOR_ANSWER = "owner_waiting_for_answer"
    BACKGROUND_ALLOWED = "background_allowed"
    BACKGROUND_SLICE_RUNNING = "background_slice_running"
    INTERRUPTED = "interrupted"
    HANDOFF_REQUIRED = "handoff_required"
    STOPPED_FOR_OWNER_DECISION = "stopped_for_owner_decision"


class ActionKind(str, Enum):
    REPLY = "Reply"
    DISPATCH = "Dispatch"
    TRIAGE_BATCH = "TriageBatch"
    EXECUTE_QUANTUM = "ExecuteQuantum"
    LISTEN = "Listen"


@dataclass
class AttentionLease:
    """Host attention lease; expiry is a proxy, not proof of absence."""

    holder: str | None
    since: float
    ttl_s: float
    last_heartbeat: float
    generation: int = 1

    def active(self, now: float) -> bool:
        return (
            self.holder is not None
            and self.ttl_s > 0
            and now < self.last_heartbeat + self.ttl_s
        )

    def heartbeat(self, now: float, generation: int) -> bool:
        """Renew only the current generation and only before expiry.

        A late heartbeat with an old generation can never revive a revoked or
        expired lease.
        """
        if generation != self.generation:
            return False
        if not self.active(now):
            return False
        self.last_heartbeat = float(now)
        return True

    def revoke(self) -> "AttentionLease":
        return replace(self, holder=None, generation=self.generation + 1)

    def as_dict(self) -> dict[str, Any]:
        return {
            "holder": self.holder,
            "since": self.since,
            "ttl_s": self.ttl_s,
            "last_heartbeat": self.last_heartbeat,
            "generation": self.generation,
        }


def new_owner_lease(now: float, ttl_s: float, generation: int = 1,
                    holder: str = "owner") -> AttentionLease:
    if ttl_s <= 0:
        raise SchedulerError("ttl_s must be > 0 (no implicit default TTL)")
    if not holder:
        raise SchedulerError("holder must not be empty")
    if generation < 1:
        raise SchedulerError("generation must be >= 1")
    return AttentionLease(
        holder=holder,
        since=float(now),
        ttl_s=float(ttl_s),
        last_heartbeat=float(now),
        generation=int(generation),
    )


@dataclass
class SchedulerState:
    """Explicit scheduler state; conservative unknown default is handoff."""

    phase: SchedulerPhase = SchedulerPhase.HANDOFF_REQUIRED
    owner_turn_pending: bool = False
    assistant_response_pending: bool = False
    background_allowed: bool = False
    current_slice_id: str | None = None
    pending_reply: bool = False
    unread_owner_msg: bool = False
    owner_presence_known: bool = False
    host_confirmed_idle: bool = False
    quiet_window_elapsed: bool = False
    epoch: int = 0
    ready_tasks: tuple[str, ...] = ()
    free_slot: bool = False
    inbox_new: int = 0
    claimed_task: str | None = None
    owner_lease: AttentionLease | None = None
    slice_ops_remaining: int = 0
    completed_ops: tuple[str, ...] = ()
    reason: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema": STATE_SCHEMA,
            "phase": self.phase.value,
            "owner_turn_pending": self.owner_turn_pending,
            "assistant_response_pending": self.assistant_response_pending,
            "background_allowed": self.background_allowed,
            "current_slice_id": self.current_slice_id,
            "pending_reply": self.pending_reply,
            "unread_owner_msg": self.unread_owner_msg,
            "owner_presence_known": self.owner_presence_known,
            "host_confirmed_idle": self.host_confirmed_idle,
            "quiet_window_elapsed": self.quiet_window_elapsed,
            "epoch": self.epoch,
            "ready_tasks": list(self.ready_tasks),
            "free_slot": self.free_slot,
            "inbox_new": self.inbox_new,
            "claimed_task": self.claimed_task,
            "owner_lease": self.owner_lease.as_dict() if self.owner_lease else None,
            "slice_ops_remaining": self.slice_ops_remaining,
            "completed_ops": list(self.completed_ops),
            "reason": self.reason,
        }


@dataclass(frozen=True)
class IntendedAction:
    """Shadow-safe intended action: never an execution receipt."""

    kind: ActionKind
    reason: str
    epoch: int
    state: str
    shadow: bool = True
    executed: bool = False
    slice_id: str | None = None
    n: int = 0
    task_id: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind.value,
            "reason": self.reason,
            "epoch": self.epoch,
            "state": self.state,
            "shadow": self.shadow,
            "executed": self.executed,
            "slice_id": self.slice_id,
            "n": self.n,
            "task_id": self.task_id,
        }


def _has_owner_pending(state: SchedulerState) -> bool:
    return (
        state.owner_turn_pending
        or state.assistant_response_pending
        or state.pending_reply
        or state.unread_owner_msg
    )


def can_start_background(state: SchedulerState, now: float) -> bool:
    """Only host-confirmed idle + explicit quiet window + no owner turn allows it.

    A timer alone (quiet_window_elapsed=True without host_confirmed_idle) is
    never sufficient. Unknown presence or an active lease is also a hold.
    """
    lease_active = state.owner_lease.active(now) if state.owner_lease else False
    return (
        state.phase == SchedulerPhase.BACKGROUND_ALLOWED
        and state.background_allowed
        and not _has_owner_pending(state)
        and state.owner_presence_known
        and state.host_confirmed_idle
        and state.quiet_window_elapsed
        and not lease_active
        and state.current_slice_id is None
    )


def _settle_idle(state: SchedulerState, now: float, *, host_confirmed_idle: bool,
                 quiet_window_elapsed: bool, owner_presence_known: bool,
                 reason: str) -> SchedulerState:
    base = replace(
        state,
        host_confirmed_idle=bool(host_confirmed_idle),
        quiet_window_elapsed=bool(quiet_window_elapsed),
        owner_presence_known=bool(owner_presence_known),
        background_allowed=False,
        reason=reason,
    )
    if _has_owner_pending(base):
        return replace(base, phase=SchedulerPhase.OWNER_TURN,
                       background_allowed=False)
    lease_active = base.owner_lease.active(now) if base.owner_lease else False
    allowed = (
        base.owner_presence_known
        and base.host_confirmed_idle
        and base.quiet_window_elapsed
        and not lease_active
        and base.current_slice_id is None
    )
    if allowed:
        return replace(base, phase=SchedulerPhase.BACKGROUND_ALLOWED,
                       background_allowed=True)
    return replace(base, phase=SchedulerPhase.HANDOFF_REQUIRED,
                   background_allowed=False)


def on_owner_message(state: SchedulerState, now: float,
                     message_id: str | None = None) -> SchedulerState:
    """Capture an owner message: immediate pending flag, epoch++, revoke lease.

    If a background slice is running the state becomes interrupted and the
    slice id is retained until the safe checkpoint is acknowledged. Confirmed
    completed operations are never rolled back.
    """
    lease = state.owner_lease.revoke() if state.owner_lease else None
    reason = f"owner_message:{message_id}" if message_id else "owner_message"
    base = replace(
        state,
        epoch=state.epoch + 1,
        owner_turn_pending=True,
        assistant_response_pending=False,
        pending_reply=True,
        unread_owner_msg=True,
        background_allowed=False,
        owner_presence_known=True,
        host_confirmed_idle=False,
        quiet_window_elapsed=False,
        owner_lease=lease,
        reason=reason,
    )
    if state.phase == SchedulerPhase.STOPPED_FOR_OWNER_DECISION:
        # Explicit owner decision is still required before any scheduling.
        return replace(base, phase=SchedulerPhase.STOPPED_FOR_OWNER_DECISION,
                       current_slice_id=state.current_slice_id,
                       slice_ops_remaining=state.slice_ops_remaining)
    if state.phase in (SchedulerPhase.BACKGROUND_SLICE_RUNNING,
                       SchedulerPhase.INTERRUPTED):
        return replace(base, phase=SchedulerPhase.INTERRUPTED,
                       current_slice_id=state.current_slice_id,
                       slice_ops_remaining=state.slice_ops_remaining)
    return replace(base, phase=SchedulerPhase.OWNER_TURN,
                   current_slice_id=None, slice_ops_remaining=0)


def begin_assistant_response(state: SchedulerState) -> SchedulerState:
    if state.phase != SchedulerPhase.OWNER_TURN:
        raise SchedulerError("assistant response can start only from owner_turn")
    return replace(
        state,
        phase=SchedulerPhase.OWNER_WAITING_FOR_ANSWER,
        owner_turn_pending=False,
        assistant_response_pending=True,
        pending_reply=True,
        unread_owner_msg=False,
        background_allowed=False,
        reason="assistant_response_started",
    )


def finish_assistant_response(state: SchedulerState, now: float, *,
                              host_confirmed_idle: bool,
                              quiet_window_elapsed: bool,
                              owner_presence_known: bool = True) -> SchedulerState:
    if state.phase != SchedulerPhase.OWNER_WAITING_FOR_ANSWER:
        raise SchedulerError("response can finish only from owner_waiting_for_answer")
    base = replace(
        state,
        assistant_response_pending=False,
        owner_turn_pending=False,
        pending_reply=False,
        unread_owner_msg=False,
        background_allowed=False,
        current_slice_id=None,
        slice_ops_remaining=0,
    )
    return _settle_idle(
        base, now,
        host_confirmed_idle=host_confirmed_idle,
        quiet_window_elapsed=quiet_window_elapsed,
        owner_presence_known=owner_presence_known,
        reason="assistant_response_finished",
    )


def allow_background(state: SchedulerState, now: float, *,
                     host_confirmed_idle: bool,
                     quiet_window_elapsed: bool,
                     owner_presence_known: bool = True) -> SchedulerState:
    """Explicit host idle grant; a quiet timer alone still ends in handoff."""
    if state.phase in (SchedulerPhase.BACKGROUND_SLICE_RUNNING,
                       SchedulerPhase.INTERRUPTED,
                       SchedulerPhase.STOPPED_FOR_OWNER_DECISION):
        return state
    return _settle_idle(
        state, now,
        host_confirmed_idle=host_confirmed_idle,
        quiet_window_elapsed=quiet_window_elapsed,
        owner_presence_known=owner_presence_known,
        reason="background_gate",
    )


def begin_background_slice(state: SchedulerState, now: float, slice_id: str,
                           budget: int = 1) -> SchedulerState:
    if not can_start_background(state, now):
        raise SchedulerError("background slice is forbidden in current state")
    if not slice_id or not slice_id.strip():
        raise SchedulerError("slice_id must not be empty")
    if isinstance(budget, bool) or not isinstance(budget, int) or not 1 <= budget <= TRIAGE_BATCH_MAX:
        raise SchedulerError("slice budget must be an integer in 1..=5")
    return replace(
        state,
        phase=SchedulerPhase.BACKGROUND_SLICE_RUNNING,
        background_allowed=False,
        current_slice_id=slice_id.strip(),
        slice_ops_remaining=budget,
        reason="background_slice_started",
    )


def record_quantum(state: SchedulerState, op_id: str | None = None) -> SchedulerState:
    if state.phase != SchedulerPhase.BACKGROUND_SLICE_RUNNING:
        raise SchedulerError("quantum can be recorded only inside a running slice")
    if state.slice_ops_remaining <= 0:
        raise SchedulerError("slice budget is exhausted; finish the slice")
    completed = state.completed_ops + ((op_id,) if op_id else ())
    return replace(
        state,
        slice_ops_remaining=state.slice_ops_remaining - 1,
        completed_ops=completed,
        reason="quantum_recorded",
    )


def finish_background_slice(state: SchedulerState, now: float, *,
                            host_confirmed_idle: bool,
                            quiet_window_elapsed: bool,
                            owner_presence_known: bool = True) -> SchedulerState:
    if state.phase != SchedulerPhase.BACKGROUND_SLICE_RUNNING:
        raise SchedulerError("finish requires background_slice_running")
    base = replace(
        state,
        current_slice_id=None,
        slice_ops_remaining=0,
        background_allowed=False,
    )
    return _settle_idle(
        base, now,
        host_confirmed_idle=host_confirmed_idle,
        quiet_window_elapsed=quiet_window_elapsed,
        owner_presence_known=owner_presence_known,
        reason="background_slice_finished",
    )


def acknowledge_interruption(state: SchedulerState, now: float, *,
                             host_confirmed_idle: bool = False,
                             quiet_window_elapsed: bool = False,
                             owner_presence_known: bool = True) -> SchedulerState:
    """Safe boundary reached: clear the slice id, retain completed_ops."""
    if state.phase != SchedulerPhase.INTERRUPTED:
        raise SchedulerError("safe boundary requires interrupted")
    base = replace(
        state,
        current_slice_id=None,
        slice_ops_remaining=0,
        background_allowed=False,
    )
    if _has_owner_pending(base):
        return replace(base, phase=SchedulerPhase.OWNER_TURN,
                       reason="interruption_checkpointed")
    return _settle_idle(
        base, now,
        host_confirmed_idle=host_confirmed_idle,
        quiet_window_elapsed=quiet_window_elapsed,
        owner_presence_known=owner_presence_known,
        reason="interruption_checkpointed",
    )


def require_handoff(state: SchedulerState, reason: str) -> SchedulerState:
    return replace(
        state,
        phase=SchedulerPhase.HANDOFF_REQUIRED,
        background_allowed=False,
        current_slice_id=None,
        slice_ops_remaining=0,
        reason=reason or "handoff_required",
    )


def stop_for_owner_decision(state: SchedulerState, reason: str = "") -> SchedulerState:
    return replace(
        state,
        phase=SchedulerPhase.STOPPED_FOR_OWNER_DECISION,
        background_allowed=False,
        current_slice_id=None,
        slice_ops_remaining=0,
        reason=reason or "stopped_for_owner_decision",
    )


def resume_from_owner_decision(state: SchedulerState, now: float, *,
                               host_confirmed_idle: bool = True,
                               quiet_window_elapsed: bool = True,
                               owner_presence_known: bool = True) -> SchedulerState:
    if state.phase != SchedulerPhase.STOPPED_FOR_OWNER_DECISION:
        raise SchedulerError("resume requires stopped_for_owner_decision")
    base = replace(
        state,
        host_confirmed_idle=bool(host_confirmed_idle),
        quiet_window_elapsed=bool(quiet_window_elapsed),
        owner_presence_known=bool(owner_presence_known),
        background_allowed=False,
        reason="owner_decision_resumed",
    )
    if _has_owner_pending(base):
        return replace(base, phase=SchedulerPhase.OWNER_TURN)
    return _settle_idle(
        base, now,
        host_confirmed_idle=host_confirmed_idle,
        quiet_window_elapsed=quiet_window_elapsed,
        owner_presence_known=owner_presence_known,
        reason="owner_decision_resumed",
    )


def next_action(state: SchedulerState, now: float,
                max_triage_items: int = TRIAGE_BATCH_MAX) -> IntendedAction:
    """ONE total deterministic selector over the explicit state.

    Priority: owner/pending reply, safe stop/handoff/interrupted/slice holds,
    then permitted Dispatch, bounded TriageBatch, one ExecuteQuantum, Listen.
    No action is executed here; all actions are shadow intentions.
    """
    if isinstance(max_triage_items, bool) or not isinstance(max_triage_items, int):
        raise SchedulerError("max_triage_items must be an int")
    max_items = max(1, min(TRIAGE_BATCH_MAX, max_triage_items))

    def action(kind: ActionKind, reason: str, **extra: Any) -> IntendedAction:
        return IntendedAction(
            kind=kind,
            reason=reason,
            epoch=state.epoch,
            state=state.phase.value,
            shadow=True,
            executed=False,
            slice_id=state.current_slice_id,
            **extra,
        )

    if state.phase == SchedulerPhase.STOPPED_FOR_OWNER_DECISION:
        return action(ActionKind.LISTEN, "stopped_for_owner_decision")
    if state.phase == SchedulerPhase.HANDOFF_REQUIRED or not state.owner_presence_known:
        if (state.owner_presence_known and state.quiet_window_elapsed
                and not state.host_confirmed_idle):
            return action(ActionKind.LISTEN, "timer_not_proof")
        return action(ActionKind.LISTEN, "handoff_required")
    if state.phase == SchedulerPhase.INTERRUPTED:
        return action(ActionKind.LISTEN, "interrupted_checkpoint_required")
    if state.phase == SchedulerPhase.BACKGROUND_SLICE_RUNNING:
        return action(ActionKind.LISTEN, "background_slice_running")
    if _has_owner_pending(state):
        reason = "pending_reply" if (state.pending_reply or state.unread_owner_msg) else "owner_turn"
        return action(ActionKind.REPLY, reason)
    if state.owner_lease is not None and state.owner_lease.active(now):
        return action(ActionKind.LISTEN, "owner_present")
    if not can_start_background(state, now):
        if state.quiet_window_elapsed and not state.host_confirmed_idle:
            return action(ActionKind.LISTEN, "timer_not_proof")
        return action(ActionKind.LISTEN, "background_not_allowed")
    if state.ready_tasks and state.free_slot:
        return action(ActionKind.DISPATCH, "permitted_ready_task",
                      task_id=state.ready_tasks[0])
    if state.inbox_new > 0:
        return action(ActionKind.TRIAGE_BATCH, "bounded_inbox",
                      n=min(max_items, state.inbox_new))
    if state.claimed_task:
        return action(ActionKind.EXECUTE_QUANTUM, "one_quantum",
                      task_id=state.claimed_task)
    return action(ActionKind.LISTEN, "idle")


class ShadowScheduler:
    """Shadow-mode logger: computes intended_action, executes nothing."""

    def __init__(self, state: SchedulerState | None = None,
                 max_triage_items: int = TRIAGE_BATCH_MAX):
        if isinstance(max_triage_items, bool) or not isinstance(max_triage_items, int) \
                or not 1 <= max_triage_items <= TRIAGE_BATCH_MAX:
            raise SchedulerError("max_triage_items must be an integer in 1..=5")
        self.state = state if state is not None else SchedulerState()
        self.max_triage_items = max_triage_items
        self.intended_history: list[dict[str, Any]] = []

    def decide(self, now: float) -> IntendedAction:
        """Write intended_action to the shadow log first; never execute it."""
        action = next_action(self.state, now, max_triage_items=self.max_triage_items)
        record = {
            "schema": SHADOW_SCHEMA,
            "at": float(now),
            "phase": self.state.phase.value,
            "epoch": self.state.epoch,
            "current_slice_id": self.state.current_slice_id,
            "intended_action": action.as_dict(),
            "shadow": True,
            "executed": False,
        }
        self.intended_history.append(record)
        return action

    def observe_owner_message(self, now: float, message_id: str | None = None) -> SchedulerState:
        self.state = on_owner_message(self.state, now, message_id)
        return self.state

    def begin_response(self) -> SchedulerState:
        self.state = begin_assistant_response(self.state)
        return self.state

    def finish_response(self, now: float, *, host_confirmed_idle: bool,
                        quiet_window_elapsed: bool,
                        owner_presence_known: bool = True) -> SchedulerState:
        self.state = finish_assistant_response(
            self.state, now, host_confirmed_idle=host_confirmed_idle,
            quiet_window_elapsed=quiet_window_elapsed,
            owner_presence_known=owner_presence_known,
        )
        return self.state

    def allow_background(self, now: float, *, host_confirmed_idle: bool,
                         quiet_window_elapsed: bool,
                         owner_presence_known: bool = True) -> SchedulerState:
        self.state = allow_background(
            self.state, now, host_confirmed_idle=host_confirmed_idle,
            quiet_window_elapsed=quiet_window_elapsed,
            owner_presence_known=owner_presence_known,
        )
        return self.state
