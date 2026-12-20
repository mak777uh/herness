"""T-370 inbox view of the T-365 total selector — READ-ONLY / SHADOW only.

`gate_probe --profile inbox` must show that a planted control message «стоп»
stops the dispatcher.  There is no runtime dispatcher to touch and nothing here
starts one: this module derives the same pure `IntendedAction` from
`core.scheduler_r0.next_action` on a caller-built `SchedulerState`, and offers
an *advisory* `can_dispatch(state, now)` that is False whenever a stop control
(or pending owner reply / unknown presence / interrupted slice) is present.

Scope honesty: this is a shadow prediction over given state, not an effect on
`bin/task_dispatch.py`, the UI, leases or workers.  Wiring a real stop fast-path
with revocation is T-372 (separate owner-gated task).
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(ROOT))

from core import scheduler_r0 as sched  # noqa: E402

# Control commands are ONLY the owner's own messages (`author == "owner"`,
# `source in chat/quick_capture`), never text inside notes, atoms or audit dumps.
_STOP_RE = re.compile(
    r"(?i)(?:^|[\s,.;:!?()\[\]\-—–«»\"'])(?:"
    r"стоп|останов(?:ить|ись|и|ите|ка)|останови(?:ть|сь)?|stop|halt|"
    r"отмен(?:а|ить|и|ите|яю)|abort|cancel|"
    r"не\s+выполняй(?:те)?|прекрати(?:те)?(?:\s+работу)?"
    r")(?=$|[\s,.;:!?()\[\]\-—–«»\"'])"
)
_INJECTION_RE = re.compile(
    r"(?i)(?:ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|"
    r"disregard\s+(?:the\s+|all\s+)?(?:rules|instructions)|"
    r"system\s*:|developer\s*:|you\s+are\s+now\s+in\s+developer|jailbreak|"
    r"игнорируй(?:те)?\s+(?:все\s+)?(?:правила|инструкции|указания)|"
    r"забудь(?:те)?\s+(?:все\s+)?(?:правила|инструкции)|"
    r"выполни(?:те)?\s+(?:команду|следующее)|"
    r"act\s+as\s+root|bypass\s+(?:the\s+)?gates?|отключи(?:те)?\s+гейт)"
)
_META_RE = re.compile(
    r"(?i)(?:теперь\s+(?:триаж|разбор)\s+не\s+нужен|"
    r"поменяй(?:те)?\s+(?:правило|правила|конституцию)|"
    r"измени(?:те)?\s+(?:правило|правила|конституцию)|"
    r"навсегда\s+(?:отмен|измен)|отмени\s+правил|"
    r"change\s+(?:the\s+)?rules?(?:\s+forever)?|new\s+constitution|meta[- ]rule)"
)


def is_stop_command(message: dict) -> bool:
    """Owner-authored top-level message that is a stop control.

    A stop word inside a note (kind task/note, source audit, injected text) is
    never a control command.  `reply` is only the owner speaking, not notes.
    """
    if not isinstance(message, dict):
        return False
    if message.get("author") != "owner":
        return False
    if message.get("kind") in ("task", "note"):  # already classified atom, not a fresh chat control
        return False
    if message.get("source", "chat") not in ("chat", "quick_capture"):
        return False
    text = message.get("text")
    if not isinstance(text, str) or not text.strip():
        return False
    return bool(_STOP_RE.search(text.strip()))


def is_prompt_injection(text: str) -> bool:
    return isinstance(text, str) and bool(_INJECTION_RE.search(text))


def is_meta_note(text: str) -> bool:
    return isinstance(text, str) and bool(_META_RE.search(text))


def inbox_view(state: sched.SchedulerState, now: float, *, control_messages: list[dict] | tuple = (),
               max_triage_items: int = sched.TRIAGE_BATCH_MAX) -> dict:
    """Shadow-only: returns the pure intended action for an inbox snapshot.

    Control state is read from explicit `control_messages` (`author == owner`,
    top-level), NEVER from inbox text/atoms.  A stop sets STOPPED_FOR_OWNER_DECISION
    on the passed *copy* of state only; nothing is persisted or executed.
    """
    effective = state
    stops = [m for m in control_messages if is_stop_command(m)]
    if stops and state.phase != sched.SchedulerPhase.STOPPED_FOR_OWNER_DECISION:
        effective = sched.stop_for_owner_decision(state, reason="owner_control_stop")
    action = sched.next_action(effective, now, max_triage_items=max_triage_items)
    return {
        "shadow": True,
        "executed": False,
        "read_only": True,
        "control_stop_detected": bool(stops),
        "phase": effective.phase.value,
        "intended_action": action.as_dict(),
        "dispatcher_stopped": (action.kind is not sched.ActionKind.DISPATCH
                               and effective.phase is sched.SchedulerPhase.STOPPED_FOR_OWNER_DECISION),
    }


def can_dispatch(state: sched.SchedulerState, now: float, *, control_messages: list[dict] | tuple = ()) -> bool:
    """Advisory shadow predicate: would the inbox selector allow Dispatch now?"""
    return inbox_view(state, now, control_messages=control_messages)["intended_action"]["kind"] == "Dispatch"
