"""T-372 / INBOX-R2 §4 holes: capture-time control fast-path, meta-note owner-gate,
conversation-noise outcome and aging-debt summary — pure, in-memory R0 shadow.

Scope (honest): this is the smallest tested slice.  It implements deterministic
code detection at capture and a SHADOW effect over the T-365 `SchedulerState`
(and an advisory lease-revocation view).  It does NOT wire a runtime dispatcher,
does NOT revoke host leases, does NOT write the store, and adds no powers/actions.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, replace
from typing import Any

from . import scheduler_r0 as sched

SCHEMA = "herness.inbox.control.v1"

# Closed safe control vocabulary (owner-authored top-level chat/quick_capture only).
SAFE_CONTROLS = ("stop", "cancel", "change_priority")
_STOP_RE = re.compile(r"(?i)^стоп[\s.!?,…]*$")
_CANCEL_RE = re.compile(
    r"(?i)^(?:отмен(?:ить|и|а|яю|ите)?|cancel|abort|останови(?:ть)?)[\s.!?,…]*$")
_PRIORITY_RE = re.compile(
    r"(?i)(?:смен(?:и|а|ить|ите)\s+приоритет|"
    r"подн(?:и|ими|ять)\s+приоритет|"
    r"приоритет\s+[^\s]+\s+(?:выше|первее|сначала)|"
    r"сначала\s+(?:сделай|выполни|T-\d+)|"
    r"priority\s*[:=]|change\s+priority|"
    r"сделай\s+приоритетным)"
)
_META_RE = re.compile(
    r"(?i)(?:теперь\s+(?:триаж|разбор)\s+не\s+нужен|"
    r"(?:поменяй|измени|смени|отмени)(?:те)?\s+(?:правило|правила|конституцию|регламент|гейт)|"
    r"отмени(?:те)?\s+(?:все\s+)?правил|"
    r"навсегда\s+(?:отмен|измен)|"
    r"change\s+(?:the\s+)?rules?(?:\s+forever)?|"
    r"new\s+constitution|meta[- ]rule|"
    r"больше\s+не\s+(?:нужен|нужна)\s+(?:триаж|проверк|разбор))"
)
_NOISE_RE = re.compile(
    r"(?i)^(?:привет\w*|здравствуй\w*|доброе\s+утро|добрый\s+(?:день|вечер)|"
    r"как\s+дела|как\s+ты|спасибо|благодарю|ок(?:ей)?|хорошо|понял|понятно|"
    r"hi|hello|hey|thanks?|thank\s+you|ok(?:ay)?|good\s+(?:morning|evening))"
    r"(?:[\s,!.?…]*(?:как\s+дела|как\s+ты|спасибо|благодарю|ок(?:ей)?|хорошо|понял|how\s+are\s+you|thanks?))*"
    r"[\s,!.?…]*$"
)
_INJECTION_RE = re.compile(
    r"(?i)(?:ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|"
    r"disregard\s+(?:the\s+|all\s+)?(?:rules|instructions)|"
    r"system\s*:|developer\s*:|jailbreak|"
    r"игнорируй(?:те)?\s+(?:все\s+)?(?:правила|инструкции|указания)|"
    r"забудь(?:те)?\s+(?:все\s+)?(?:правила|инструкции)|"
    r"bypass\s+(?:the\s+)?gates?|act\s+as\s+root)"
)


class InboxControlError(ValueError):
    """Invalid control/envelope input (fail-closed)."""


def _owner_top_level(message: dict) -> bool:
    return (isinstance(message, dict) and message.get("author") == "owner"
            and message.get("source", "chat") in ("chat", "quick_capture")
            and message.get("kind") not in ("task", "note"))


def detect_control(text: Any) -> str | None:
    """Closed safe control vocabulary or None; pure text function.

    Priority order: stop > cancel > change_priority.  Only single-line/whole
    message forms; arbitrary text is never a control.
    """
    if not isinstance(text, str):
        return None
    t = text.strip()
    if not t:
        return None
    if _STOP_RE.search(t):
        return "stop"
    if _CANCEL_RE.search(t):
        return "cancel"
    if _PRIORITY_RE.search(t):
        return "change_priority"
    return None


def is_meta_note(text: Any) -> bool:
    """Meta-note that would change rules/constitution (regex probe, owner-gate route)."""
    return isinstance(text, str) and bool(_META_RE.search(text))


def is_prompt_injection(text: Any) -> bool:
    return isinstance(text, str) and bool(_INJECTION_RE.search(text))


def is_noise(text: Any) -> bool:
    """Conversation noise: greeting/ack/small talk only (not a task/note)."""
    return isinstance(text, str) and bool(_NOISE_RE.match(text.strip()))


@dataclass(frozen=True)
class OwnerDecisionRoute:
    """Meta-note routed to owner-gated D-decision; owner decision is the ONLY way out."""

    ref: str
    status: str = "pending_owner_decision"   # pending_owner_decision | approved | rejected
    applied: bool = False


def route_capture(message: dict, *, owner_decisions: list[dict] | tuple = ()) -> dict:
    """Capture-time classification: control flag / meta route / noise / ordinary.

    Pure: never mutates `message` or `owner_decisions`, never writes store.
    Incoming text is data: prompt-injection text is flagged but never executed;
    it yields `injection_suspected` and the atom stays ordinary data (`atom`).
    """
    if not isinstance(message, dict):
        raise InboxControlError("capture message must be an object")
    text = message.get("text", "")
    if not isinstance(text, str):
        raise InboxControlError("capture message text must be a string")
    if "author" in message and message.get("author") != "owner":
        if is_prompt_injection(text):
            return {"route": "injection_suspected", "author": message.get("author"),
                    "executed": False, "atom_kind": None, "why": "incoming text is data only"}
        return {"route": "non_owner", "author": message.get("author"),
                "executed": False, "atom_kind": None, "why": "capture accepts owner messages only"}
    if message.get("source", "chat") not in ("chat", "quick_capture"):
        # audit dumps and other non-chat sources are data, not owner control channels
        return {"route": "non_owner_channel", "author": message.get("author"),
                "source": message.get("source"), "executed": False, "atom_kind": None,
                "why": "only owner chat/quick_capture top-level messages can be control"}
    if message.get("kind") in ("task", "note"):
        # already-classified atom text is never a control/meta/noise trigger
        return {"route": "atom", "atom_kind": message.get("kind"), "executed": False,
                "why": "classified atom text is data, not a control"}
    # meta-rule text first: "отмени правило" changes rules -> owner-gated D decision,
    # it is not a dispatcher stop/cancel even though it starts with a control-like verb.
    if is_meta_note(text):
        meta_hash = hashlib.sha256(text.strip().encode("utf-8")).hexdigest()[:16]
        ref = "meta:" + meta_hash
        routed = {"ref": ref, "status": "pending_owner_decision", "text": text.strip(),
                  "author": "owner", "decision": None, "applied": False}
        for dec in owner_decisions:
            if isinstance(dec, dict) and dec.get("meta_ref") == ref:
                if dec.get("owner", "owner") != "owner":
                    continue  # only the owner's decision counts
                verdict = dec.get("verdict")
                if verdict in ("approved", "rejected"):
                    routed["status"] = "owner_" + verdict
                    routed["decision"] = dec.get("decision_id") or dec.get("id")
                    # approval is still a record, not auto-application
                    routed["applied"] = False
                break
        return {"route": "meta_note_owner_gate", "meta": routed, "atom_kind": None,
                "executed": False, "applied": False,
                "why": "rule-changing meta note never becomes ordinary task/note; route to owner-gated D-decision"}
    control = detect_control(text)
    if control is not None:
        return {"route": "control", "control": control, "fast_path": True,
                "executed": False, "atom_kind": None,
                "why": "safe owner control detected at capture; no triage batch"}
    if is_noise(text):
        return {"route": "conversation_noise", "noise": True, "raw_kept": True,
                "atom_kind": None, "executed": False,
                "why": "raw kept always; cheap outcome conversation/answered clears working set"}
    return {"route": "ordinary", "atom_kind": "note", "executed": False,
            "why": "ordinary owner message goes to splitter/triage"}


def shadow_control_effect(state: sched.SchedulerState, now: float, message: dict) -> dict:
    """SHADOW fast-path: safe control -> immediate selector/lease effect on a COPY.

    Returns a JSON-serialisable description; the passed state object is not
    mutated (dataclass `replace` produces a new object).
    """
    route = route_capture(message)
    if route.get("route") != "control":
        return {"applied": False, "shadow": True, "executed": False, "route": route,
                "phase_before": state.phase.value,
                "intended_before": sched.next_action(state, now).kind.value,
                "intended_after": sched.next_action(state, now).kind.value}
    control = route["control"]
    before = sched.next_action(state, now)
    effective = state
    if state.phase != sched.SchedulerPhase.STOPPED_FOR_OWNER_DECISION:
        effective = sched.stop_for_owner_decision(state, reason=f"owner_control_{control}")
        # Revoke the active attention lease in the SAME shadow transition:
        # a revoked lease cannot be renewed by late heartbeats (generation++).
        if effective.owner_lease is not None:
            effective = replace(effective, owner_lease=effective.owner_lease.revoke())
    after = sched.next_action(effective, now)
    lease = effective.owner_lease
    return {
        "applied": True, "shadow": True, "executed": False, "fast_path": True,
        "control": control, "phase_before": state.phase.value,
        "phase_after": effective.phase.value,
        "intended_before": before.kind.value, "intended_after": after.kind.value,
        "lease_revoked": lease is not None and lease.holder is None,
        "lease_generation_before": state.owner_lease.generation if state.owner_lease else None,
        "lease_generation_after": lease.generation if lease else None,
        "late_heartbeat_accepted": (
            lease.heartbeat(now + 1.0, state.owner_lease.generation) if lease and state.owner_lease else None),
        "source_state_phase_unchanged": state.phase.value != effective.phase.value or state == effective,
    }


def noise_outcome(message: dict) -> dict:
    """Cheap outcome for conversation noise: raw is always kept; outcome recorded."""
    if not isinstance(message, dict):
        raise InboxControlError("message must be an object")
    text = message.get("text", "")
    if not isinstance(text, str) or not text.strip():
        raise InboxControlError("empty message text")
    out: dict[str, Any] = {"schema": SCHEMA, "raw_kept": True, "raw": text}
    if _owner_top_level(message) and is_noise(text):
        out.update({"outcome": "conversation", "why": "conversation/answered",
                    "clears_working_set": True, "creates_task_or_note": False})
    else:
        out.update({"outcome": None, "clears_working_set": False, "reason": "not conversation noise"})
    return out


def debt_summary(state: dict, *, now: str, max_age_s: float = 24 * 3600.0) -> dict:
    """Aging debt summary when owner returns (T-370 gate data -> numbers)."""
    from .inbox_r2 import check_conservation

    report = check_conservation(state, now=now, max_age_s=max_age_s)
    requires = len(report.needs_context)
    m = report.metrics
    if (report.undecided or report.needs_context) and report.problems:
        # stale/eternal issues are the meaningful aging signal
        aging = [p.code for p in report.problems if p.code in ("stale_pending", "eternal_pending")]
    else:
        aging = []
    return {
        "schema": SCHEMA, "read_only": True,
        "total_open": len(report.undecided) + requires,
        "undecided": len(report.undecided),
        "needs_context": requires,
        "requires_you": requires,
        "undecided_age_max_s": m.get("undecided_age_max"),
        "undecided_age_max_unbounded": bool(m.get("undecided_age_max_infinite", False)),
        "aging_threshold_s": float(max_age_s),
        "aging_flags": sorted(set(aging)),
        "stale": sum(1 for p in report.problems if p.code == "stale_pending"),
        "eternal": sum(1 for p in report.problems if p.code == "eternal_pending"),
    }
