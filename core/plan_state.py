"""D-92/T-152: DSH-compatible todo checklist state (P0/P1).

Owner decision 2026-12-16: short plan 3–7 items in chat and for board tasks,
**not Plan mode** (D-38 stays). Contract follows DSH todo_write: whole-list
replacement, statuses pending/in_progress/completed, one in_progress, no ids,
no shared lists. A plan is an agent's working list, never acceptance/evidence.

Events: journal `todo/write` (DSH-style name); UI stream `todo_write`.
History rows: `todos` (list of items); board task: optional `plan` object
`{items, revision, updated_at}`. Text is plain data: no markdown execution,
no secrets/chain-of-thought; length and line limits apply.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

SCHEMA = "herness.plan.v1"
EVENT_TYPE = "todo/write"
STREAM_EVENT = "todo_write"
STATUSES = ("pending", "in_progress", "completed")
MIN_ITEMS = 3
MAX_ITEMS = 7
MAX_CONTENT_CHARS = 160


class PlanError(ValueError):
    """Invalid todo list/plan (fail-closed, visible error)."""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _clean_content(value: Any) -> str:
    if not isinstance(value, str):
        raise PlanError("todos[].content: ожидалась строка")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        raise PlanError("todos[].content: переводы строк/управляющие символы запрещены")
    content = " ".join(value.split())
    if not content:
        raise PlanError("todos[].content: пустой пункт")
    if len(content) > MAX_CONTENT_CHARS:
        raise PlanError(f"todos[].content: больше {MAX_CONTENT_CHARS} символов")
    return content


def validate_todos(value: Any, *, allow_empty: bool = True) -> list[dict]:
    """Validate a whole-list todo payload; return a normalized copy.

    Empty list is the DSH clear operation. A non-empty plan is 3..7 short items,
    at most one in_progress, unique normalized content, exact keys content/status.
    """
    if not isinstance(value, list):
        raise PlanError("todos: ожидался список (whole-list replace)")
    if not value:
        if allow_empty:
            return []
        raise PlanError("todos: пустой список допустим только для очистки")
    if not (MIN_ITEMS <= len(value) <= MAX_ITEMS):
        raise PlanError(f"todos: нужно {MIN_ITEMS}..{MAX_ITEMS} пунктов (или пустой список для очистки)")
    out: list[dict] = []
    seen: set[str] = set()
    in_progress = 0
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            raise PlanError(f"todos[{index}]: ожидался объект")
        if set(item) != {"content", "status"}:
            raise PlanError(f"todos[{index}]: только поля content и status")
        content = _clean_content(item.get("content"))
        status = item.get("status")
        if status not in STATUSES:
            raise PlanError(f"todos[{index}].status: ожидалось {'|'.join(STATUSES)}")
        key = content.casefold()
        if key in seen:
            raise PlanError(f"todos[{index}]: дублирующийся пункт")
        seen.add(key)
        if status == "in_progress":
            in_progress += 1
        out.append({"content": content, "status": status})
    if in_progress > 1:
        raise PlanError("todos: не больше одного in_progress")
    return out


def make_plan(todos: Any, *, previous: Any = None, now: str | None = None) -> dict:
    """Build a board plan object {items, revision, updated_at} (whole-list)."""
    items = validate_todos(todos)
    previous_revision = 0
    if isinstance(previous, dict):
        old = previous.get("revision")
        if isinstance(old, int) and not isinstance(old, bool) and old >= 0:
            previous_revision = old
    return {
        "items": items,
        "revision": previous_revision + 1,
        "updated_at": now or now_iso(),
    }


def validate_plan(plan: Any) -> dict:
    """Strict board plan validation (optional task field). Empty items = cleared plan."""
    if not isinstance(plan, dict):
        raise PlanError("plan: ожидался объект")
    if set(plan) != {"items", "revision", "updated_at"}:
        raise PlanError("plan: только поля items, revision, updated_at")
    items = validate_todos(plan.get("items"))
    revision = plan.get("revision")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        raise PlanError("plan.revision: ожидалось целое >= 1")
    updated_at = plan.get("updated_at")
    if not isinstance(updated_at, str) or not updated_at.strip():
        raise PlanError("plan.updated_at: ожидалась непустая строка")
    return {"items": items, "revision": revision, "updated_at": updated_at.strip()}


def todos_from_plan(plan: Any) -> list[dict]:
    """Tolerant read for history/UI projections; invalid plan → []."""
    try:
        if isinstance(plan, dict):
            return validate_todos(plan.get("items"))
    except PlanError:
        pass
    return []


def todo_event(todos: Any, *, revision: int = 1, task_id: str | None = None,
               updated_at: str | None = None) -> dict:
    """Payload for journal `todo/write` (and stream `todo_write` without type)."""
    items = validate_todos(todos)
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        raise PlanError("todo/write: revision ожидалось целое >= 1")
    payload = {"todos": items, "revision": revision, "updated_at": updated_at or now_iso()}
    if task_id:
        if not isinstance(task_id, str) or not task_id.strip():
            raise PlanError("todo/write: task_id пустой")
        payload["task_id"] = task_id.strip()
    return payload


def todos_from_event(payload: Any) -> list[dict]:
    """Tolerant projection from an event payload (`todos` or board-style `items`)."""
    if not isinstance(payload, dict):
        return []
    for key in ("todos", "items"):
        if key in payload:
            try:
                return validate_todos(payload[key])
            except PlanError:
                return []
    return []


def dump_todos(value: Any) -> str:
    return json.dumps(validate_todos(value), ensure_ascii=False)
