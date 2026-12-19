"""T-477 / ORCA adoption P1: generic lifecycle hooks for tool calls (pure, in-memory, NOT wired to runtime).

Events: pre_tool, post_tool, on_refusal, on_error.
HookRegistry: register(name, phase, fn, priority=100, order=auto) — dispatch ordered by
(priority, registration_order); every handler gets a hook context (`HookContext`: event, call_id,
agent, cell, tool, capability, args_digest, decision, result_digest, error) and returns:
  - pre_tool: None/"allow" (continue), {"decision": "allow"|"deny"|"rewrite", "reason"?, "args_digest"?}
              "deny" stops remaining handlers (deny precedence) and the tool call must not run.
  - post_tool/on_refusal/on_error: ignored return (observation).
No exception escapes: a failing hook is caught, logged into HookResult.errors, and treated as
non-allow for pre_tool (fail-closed: deny) unless fail_closed=False.
Bounded event history (maxlen, oldest dropped) + snapshot()/clear().
"""
from __future__ import annotations

import threading
from dataclasses import dataclass, field, asdict
from typing import Any, Callable

SCHEMA = "herness.tool-call-hooks.v1"
PHASES = ("pre_tool", "post_tool", "on_refusal", "on_error")


@dataclass
class ToolCallEvent:
    call_id: str
    agent: str = ""
    cell: str = ""
    tool: str = ""
    capability: str = ""
    args_digest: str = ""
    decision: str = ""          # "" (pending) | allow | deny | rewrite
    reason: str = ""
    result_digest: str = ""
    error: str = ""
    phase: str = ""
    seq: int = 0

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class HookContext:
    event: str
    call_id: str
    agent: str = ""
    cell: str = ""
    tool: str = ""
    capability: str = ""
    args_digest: str = ""
    decision: str = ""
    result_digest: str = ""
    error: str = ""
    payload: Any = None


@dataclass
class HookResult:
    event: str
    call_id: str
    decision: str = "allow"      # allow | deny | rewrite
    reason: str = ""
    args_digest: str = ""
    handled_by: list[str] = field(default_factory=list)
    errors: list[dict[str, str]] = field(default_factory=list)
    schema: str = SCHEMA

    def as_dict(self) -> dict[str, Any]:
        return {"schema": self.schema, "event": self.event, "call_id": self.call_id, "decision": self.decision,
                "reason": self.reason, "args_digest": self.args_digest, "handled_by": list(self.handled_by),
                "errors": list(self.errors)}


@dataclass
class _Entry:
    name: str
    phase: str
    fn: Callable[[HookContext], Any]
    priority: int
    order: int


class HookRegistry:
    def __init__(self, *, max_events: int = 100, fail_closed: bool = True):
        if max_events <= 0:
            raise ValueError("max_events must be > 0")
        self._lock = threading.Lock()
        self._entries: dict[tuple[str, str], _Entry] = {}
        self._order = 0
        self.max_events = int(max_events)
        self.fail_closed = bool(fail_closed)
        self._events: list[ToolCallEvent] = []
        self._seq = 0

    # ---- registration
    def register(self, name: str, phase: str, fn: Callable[[HookContext], Any], priority: int = 100) -> None:
        if phase not in PHASES:
            raise ValueError(f"unknown phase {phase!r}; expected one of {PHASES}")
        if not name or not callable(fn):
            raise ValueError("name and callable fn are required")
        with self._lock:
            if (name, phase) in self._entries:
                raise ValueError(f"hook {name!r} already registered for phase {phase!r}")
            self._order += 1
            self._entries[(name, phase)] = _Entry(name=name, phase=phase, fn=fn, priority=int(priority), order=self._order)

    def unregister(self, name: str, phase: str) -> bool:
        with self._lock:
            return self._entries.pop((name, phase), None) is not None

    def ordered(self, phase: str) -> list[str]:
        with self._lock:
            return [e.name for e in sorted((e for e in self._entries.values() if e.phase == phase), key=lambda e: (e.priority, e.order))]

    def _record(self, ev: ToolCallEvent) -> None:
        with self._lock:
            self._seq += 1
            ev.seq = self._seq
            self._events.append(ev)
            if len(self._events) > self.max_events:
                del self._events[:-self.max_events]

    def history(self) -> list[ToolCallEvent]:
        with self._lock:
            return list(self._events)

    def snapshot(self) -> dict[str, Any]:
        return {"schema": SCHEMA, "events": [e.as_dict() for e in self.history()],
                "phases": {p: self.ordered(p) for p in PHASES}, "max_events": self.max_events}

    def clear(self) -> None:
        with self._lock:
            self._events.clear()

    # ---- dispatch
    def _dispatch(self, ctx: HookContext, *, collect_pre_result: bool) -> tuple[str, str, str, list[str], list[dict[str, str]]]:
        decision, reason, args_digest = "allow", "", ctx.args_digest
        orig_digest = ctx.args_digest
        handled: list[str] = []; errors: list[dict[str, str]] = []
        with self._lock:
            entries = sorted((e for e in self._entries.values() if e.phase == ctx.event), key=lambda e: (e.priority, e.order))
        for e in entries:
            try:
                out = e.fn(ctx)
                handled.append(e.name)
                if collect_pre_result and isinstance(out, dict) and out.get("decision") == "deny":
                    decision, reason = "deny", str(out.get("reason", ""))
                    args_digest = orig_digest
                    handled_by = handled
                    break  # deny precedence: stop further pre hooks; deny overrides any prior rewrite
                if collect_pre_result and isinstance(out, dict) and out.get("decision") == "rewrite":
                    # sticky: a later allow/None does not clear an earlier rewrite unless a later explicit allow-override is requested via "override": True
                    if decision != "rewrite" or out.get("override") is True:
                        decision = "rewrite"; reason = str(out.get("reason", ""))
                        if isinstance(out.get("args_digest"), str) and out["args_digest"]:
                            args_digest = out["args_digest"]
                        elif out.get("override") is True:
                            args_digest = orig_digest
                ctx.decision = decision; ctx.args_digest = args_digest; ctx.reason = reason
            except Exception as exc:  # noqa: BLE001 - no exception escapes
                errors.append({"hook": e.name, "error": type(exc).__name__})
                handled.append(e.name)
                if collect_pre_result and self.fail_closed:
                    decision, reason = "deny", f"hook-error:{e.name}:{type(exc).__name__}"
                    break
        return decision, reason, args_digest, handled, errors

    def emit_pre(self, *, call_id: str, agent: str = "", cell: str = "", tool: str = "", capability: str = "",
                 args_digest: str = "", payload: Any = None) -> HookResult:
        """Run pre_tool hooks in order. Returns HookResult(decision allow|deny|rewrite, args_digest, reason, errors)."""
        ctx = HookContext(event="pre_tool", call_id=call_id, agent=agent, cell=cell, tool=tool, capability=capability,
                          args_digest=args_digest, payload=payload)
        decision, reason, new_digest, handled, errors = self._dispatch(ctx, collect_pre_result=True)
        self._record(ToolCallEvent(call_id=call_id, agent=agent, cell=cell, tool=tool, capability=capability,
                                   args_digest=new_digest if decision in ("allow", "rewrite") else args_digest,
                                   decision=decision, reason=reason, phase="pre_tool"))
        return HookResult(event="pre_tool", call_id=call_id, decision=decision, reason=reason,
                          args_digest=new_digest, handled_by=handled, errors=errors)

    def emit_post(self, *, call_id: str, agent: str = "", cell: str = "", tool: str = "", capability: str = "",
                  args_digest: str = "", result_digest: str = "", payload: Any = None) -> HookResult:
        ctx = HookContext(event="post_tool", call_id=call_id, agent=agent, cell=cell, tool=tool, capability=capability,
                          args_digest=args_digest, result_digest=result_digest, payload=payload)
        _, reason, _, handled, errors = self._dispatch(ctx, collect_pre_result=False)
        self._record(ToolCallEvent(call_id=call_id, agent=agent, cell=cell, tool=tool, capability=capability,
                                   args_digest=args_digest, decision="completed", result_digest=result_digest,
                                   phase="post_tool"))
        return HookResult(event="post_tool", call_id=call_id, decision="allow", reason=reason, args_digest=args_digest,
                          handled_by=handled, errors=errors)

    def emit_refusal(self, *, call_id: str, agent: str = "", cell: str = "", tool: str = "", capability: str = "",
                     args_digest: str = "", decision: str = "deny", reason: str = "", payload: Any = None) -> HookResult:
        ctx = HookContext(event="on_refusal", call_id=call_id, agent=agent, cell=cell, tool=tool, capability=capability,
                          args_digest=args_digest, decision=decision, payload=payload)
        _, _, _, handled, errors = self._dispatch(ctx, collect_pre_result=False)
        self._record(ToolCallEvent(call_id=call_id, agent=agent, cell=cell, tool=tool, capability=capability,
                                   args_digest=args_digest, decision=decision or "deny", reason=reason, phase="on_refusal"))
        return HookResult(event="on_refusal", call_id=call_id, decision=decision or "deny", reason=reason,
                          args_digest=args_digest, handled_by=handled, errors=errors)

    def emit_error(self, *, call_id: str, agent: str = "", cell: str = "", tool: str = "", capability: str = "",
                   args_digest: str = "", error: str = "", payload: Any = None) -> HookResult:
        ctx = HookContext(event="on_error", call_id=call_id, agent=agent, cell=cell, tool=tool, capability=capability,
                          args_digest=args_digest, error=error, payload=payload)
        _, _, _, handled, errors = self._dispatch(ctx, collect_pre_result=False)
        self._record(ToolCallEvent(call_id=call_id, agent=agent, cell=cell, tool=tool, capability=capability,
                                   args_digest=args_digest, decision="error", error=error, phase="on_error"))
        return HookResult(event="on_error", call_id=call_id, decision="error", args_digest=args_digest,
                          reason=error, handled_by=handled, errors=errors)
