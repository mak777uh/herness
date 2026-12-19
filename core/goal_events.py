"""T-499 P3: pure event-sourced goal state + CAS + separate activation flag.

Design (DSH goal.md ideas): durable phase answers what happened to the objective
(active / completed / blocked / paused); process-local activation answers whether
a continuation consumer may start another round. Activation is NEVER inferred from
durable phase alone — callers must explicitly activate.
"""
from __future__ import annotations
from dataclasses import dataclass, replace, field

PHASES = ("active", "completed", "blocked", "paused")
TERMINAL = ("completed",)

class GoalError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message); self.code = code; self.message = message

@dataclass(frozen=True)
class GoalRef:
    id: str
    revision: int
    def __post_init__(self):
        if not self.id or not isinstance(self.id, str): raise GoalError("bad-id", "goal id required")
        if not isinstance(self.revision, int) or isinstance(self.revision, bool) or self.revision <= 0:
            raise GoalError("bad-revision", "revision must be positive int")

@dataclass(frozen=True)
class GoalState:
    ref: GoalRef
    phase: str = "active"
    rounds: int = 0
    max_rounds: int = 100
    blockers: tuple[str, ...] = ()
    note: str = ""

@dataclass
class GoalActivation:
    """Process-local flag: may a continuation consumer start another round now?"""
    active: bool = False
    def arm(self) -> None: self.active = True
    def disarm(self) -> None: self.active = False

class GoalStore:
    def __init__(self, state: GoalState):
        self._s = state
    def state(self) -> GoalState: return self._s
    def _accept(self, new: GoalState, *, ref: GoalRef) -> GoalState:
        if ref != self._s.ref: raise GoalError("stale-ref", f"expected {self._s.ref}, got {ref}")
        new = replace(new, ref=GoalRef(self._s.ref.id, self._s.ref.revision + 1))
        self._s = new
        return new
    def mutate(self, ref: GoalRef, **changes) -> GoalState:
        allowed = {"phase", "rounds", "max_rounds", "blockers", "note"}
        unknown = set(changes) - allowed
        if unknown: raise GoalError("unknown-field", f"unknown: {sorted(unknown)}")
        if "phase" in changes and changes["phase"] not in PHASES: raise GoalError("bad-phase", "invalid phase")
        round_inc = changes.pop("round", 0)
        rounds = self._s.rounds + int(round_inc)
        if rounds < 0 or rounds > self._s.max_rounds: raise GoalError("round-limit", "rounds out of range")
        if self._s.phase in TERMINAL and changes: raise GoalError("terminal", "completed goal is immutable")
        new = replace(self._s, **changes)
        return self._accept(new, ref=ref)
    def start_round(self, ref: GoalRef, activation: GoalActivation) -> GoalState:
        if not activation.active: raise GoalError("not-activated", "continuation not activated in this process")
        if self._s.phase != "active": raise GoalError("not-active", f"phase={self._s.phase}")
        new = replace(self._s, rounds=self._s.rounds + 1 if self._s.rounds < self._s.max_rounds else (_ for _ in ()).throw(GoalError("round-limit", "max rounds reached")))
        return self._accept(new, ref=ref)
    def events(self) -> list[dict]:
        s = self._s
        return [{"type": "goal.state", "id": s.ref.id, "revision": s.ref.revision, "phase": s.phase, "rounds": s.rounds}]
