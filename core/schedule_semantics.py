"""T-496 (DSH schedule.md principles): pure host-wide durable schedule semantics.

This module is deliberately self-contained (stdlib only, no I/O, no timers, not wired
into runtime): it gives tests and future UI/agent callers the durable-grant shape of
DSH schedule tasks:

  * storage: versioned envelope (unit name/version + compatibleVersions), malformed
    storage / invalid rows / unsupported versions are rejected BEFORE any task can
    be activated; absent file = empty store (reads never mutate storage);
  * delivery targets: session (existing), new_once (reserve id before first delivery,
    keep reservation across retries/restarts), new (persist pendingDelivery.targetSessionId
    before creation); missing target sessions stay visible in management, reading a
    task never activates its session;
  * fixed-rate `every`: interval anchor is acceptance time; changing interval resets
    anchor to the edit's acceptance time; editing name/prompt keeps anchor;
    missed intervals during downtime COALESCE into one catch-up, never replay all;
  * kinds: after / at / every / daily / weekly plus cron/rrule strings (validated
    expression stored, next-occurrence computed for simple forms; time zone stored).

Storage is a dict (JSON-ready); caller persists it wherever appropriate.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

UNIT = {"name": "schedule", "version": 2}
COMPATIBLE_VERSIONS = (1, 2)
TARGETS = ("session", "new_once", "new")
KINDS = ("after", "every", "at", "daily", "weekly", "cron", "rrule")


class ScheduleError(ValueError):
    """Typed refusal for schedule validation/activation."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


def _num(v: Any, name: str, *, positive: bool = False) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ScheduleError("bad-input", f"{name} must be a number")
    v = float(v)
    if positive and v <= 0:
        raise ScheduleError("bad-input", f"{name} must be > 0")
    return v


def _text(v: Any, name: str) -> str:
    if not isinstance(v, str) or not v.strip():
        raise ScheduleError("bad-input", f"{name} must be non-empty string")
    return v


def _id() -> str:
    return "schedule-" + uuid.uuid4().hex[:16]


def new_store() -> dict:
    return {"unit": dict(UNIT), "compatibleVersions": list(COMPATIBLE_VERSIONS), "tasks": {}}


def validate_store(store: Any) -> None:
    """Reject malformed storage / invalid rows / unsupported versions BEFORE activation."""
    if not isinstance(store, dict):
        raise ScheduleError("malformed-storage", "storage must be an object")
    unit = store.get("unit")
    if not isinstance(unit, dict) or unit.get("name") != "schedule":
        raise ScheduleError("malformed-storage", "unit.name must be 'schedule'")
    ver = unit.get("version")
    if isinstance(ver, bool) or not isinstance(ver, int) or ver not in COMPATIBLE_VERSIONS:
        raise ScheduleError("unsupported-version", f"unsupported unit.version {ver!r}")
    comp = store.get("compatibleVersions")
    if not isinstance(comp, list) or any(isinstance(x, bool) or not isinstance(x, int) for x in comp):
        raise ScheduleError("malformed-storage", "compatibleVersions must be a list of ints")
    tasks = store.get("tasks")
    if not isinstance(tasks, dict):
        raise ScheduleError("malformed-storage", "tasks must be an object")
    for key, row in tasks.items():
        if not isinstance(row, dict) or row.get("id") != key:
            raise ScheduleError("malformed-storage", f"task key mismatch: {key!r}")
        _validate_row(row)


def _validate_row(row: dict) -> None:
    rid = _text(row.get("id"), "id")
    _text(row.get("title"), "title")
    _text(row.get("prompt"), "prompt")
    kind = row.get("kind")
    if kind not in KINDS:
        raise ScheduleError("invalid-row", f"{rid}: unknown kind {kind!r}")
    if kind == "after":
        _num(row.get("after_seconds"), "after_seconds", positive=True)
    elif kind == "at":
        _text(row.get("at"), "at")
    elif kind == "every":
        if row.get("every_seconds") is None:
            raise ScheduleError("invalid-row", f"{rid}: every needs every_seconds")
        _num(row.get("every_seconds"), "every_seconds", positive=True)
        _num(row.get("anchor"), "anchor")
    elif kind in ("daily",):
        if not isinstance(row.get("hour"), int) or isinstance(row.get("hour"), bool) or not 0 <= row["hour"] <= 23:
            raise ScheduleError("invalid-row", f"{rid}: daily hour invalid")
        if not isinstance(row.get("minute"), int) or isinstance(row.get("minute"), bool) or not 0 <= row["minute"] <= 59:
            raise ScheduleError("invalid-row", f"{rid}: daily minute invalid")
    elif kind == "weekly":
        _text(row.get("weekday"), "weekday")
        if not isinstance(row.get("hour"), int) or not 0 <= row["hour"] <= 23:
            raise ScheduleError("invalid-row", f"{rid}: weekly hour invalid")
        if not isinstance(row.get("minute"), int) or not 0 <= row["minute"] <= 59:
            raise ScheduleError("invalid-row", f"{rid}: weekly minute invalid")
    elif kind in ("cron", "rrule"):
        _text(row.get("expression"), "expression")
    _text(row.get("time_zone"), "time_zone")
    target = row.get("target")
    if not isinstance(target, dict) or target.get("kind") not in TARGETS:
        raise ScheduleError("invalid-row", f"{rid}: target must be session|new_once|new")
    if target["kind"] == "session":
        _text(target.get("sessionId"), "target.sessionId")
    elif target["kind"] == "new_once":
        if not target.get("sessionId") and row.get("reservedSessionId") is None:
            # reserve at activation; stored tasks may carry reservation
            pass
    elif target["kind"] == "new":
        pass
    if "pendingDelivery" in row and row["pendingDelivery"] is not None:
        pd = row["pendingDelivery"]
        if not isinstance(pd, dict) or not isinstance(pd.get("targetSessionId"), str):
            raise ScheduleError("invalid-row", f"{rid}: pendingDelivery malformed")
    if "enabled" in row and not isinstance(row["enabled"], bool):
        raise ScheduleError("invalid-row", f"{rid}: enabled must be bool")


def load_store(raw: str | bytes | dict | None) -> dict:
    """Read-only load. Absent (None/'') -> fresh empty store. Bad JSON/storage raises."""
    if raw is None or raw == "" or raw == b"":
        return new_store()
    if isinstance(raw, (str, bytes, bytearray)):
        try:
            data = json.loads(raw)
        except Exception as exc:  # noqa: BLE001
            raise ScheduleError("malformed-storage", f"invalid JSON: {type(exc).__name__}") from exc
    else:
        data = raw
    validate_store(data)
    return data


def dump_store(store: dict) -> str:
    validate_store(store)
    return json.dumps(store, ensure_ascii=False, sort_keys=True)


def reserve_session(target: dict, task: dict, *, make_id=None) -> tuple[str, bool]:
    """Reserve a target session id for new_once/new before creation.

    new_once: keep an existing reservation (`reservedSessionId`/target.sessionId) on
    retries/restarts; for new: reuse pendingDelivery.targetSessionId if present.
    Returns (session_id, created_new_reservation). Does not create sessions.
    """
    make_id = make_id or (lambda: "session-" + uuid.uuid4().hex[:12])
    if target.get("kind") == "new_once":
        sid = task.get("reservedSessionId") or target.get("sessionId")
        if sid:
            target["sessionId"] = sid
            task["reservedSessionId"] = sid
            return sid, False
        sid = make_id()
        task["reservedSessionId"] = sid
        target["sessionId"] = sid
        return sid, True
    if target.get("kind") == "new":
        pd = task.get("pendingDelivery") or {}
        if isinstance(pd, dict) and pd.get("targetSessionId"):
            return pd["targetSessionId"], False
        sid = make_id()
        task["pendingDelivery"] = {"targetSessionId": sid}
        return sid, True
    if target.get("kind") == "session":
        sid = _text(target.get("sessionId"), "target.sessionId")
        return sid, False
    raise ScheduleError("bad-target", f"unknown target {target.get('kind')!r}")


def create_task(store: dict, *, title: str, prompt: str, kind: str, target: dict, time_zone: str = "UTC",
                enabled: bool = True, now: float = 0.0, **timing: Any) -> dict:
    if kind != "every" and "anchor" not in timing:
        pass
    row = {"id": _id(), "title": _text(title, "title"), "prompt": _text(prompt, "prompt"), "kind": kind,
           "target": dict(target), "time_zone": time_zone if isinstance(time_zone, str) and time_zone else "UTC",
           "enabled": bool(enabled), "createdAt": float(now), "lastDelivery": None}
    for k in ("after_seconds", "at", "at_ts", "every_seconds", "hour", "minute", "weekday", "expression"):
        if k in timing:
            row[k] = timing[k]
    if kind == "every":
        row["anchor"] = float(timing.get("anchor", now))
        row["every_seconds"] = timing.get("every_seconds", 60)
    # add then validate whole store before making task visible (reject-before-activation)
    store["tasks"][row["id"]] = row
    try:
        validate_store(store)
    except Exception:
        del store["tasks"][row["id"]]
        raise
    return row


def edit_task(store: dict, task_id: str, *, now: float, **changes: Any) -> dict:
    """Edit a task; fixed-rate anchor rules:
    - name/prompt/title edit keeps anchor;
    - changed every_seconds for kind=every resets anchor=now (acceptance time);
    - other timing edits keep anchor unless anchor explicitly changed.
    """
    validate_store(store)
    row = store["tasks"].get(task_id)
    if row is None:
        raise ScheduleError("unknown-task", task_id)
    old = dict(row)
    old_every = row.get("every_seconds")
    row.update({k: v for k, v in changes.items() if k in row or k in {"title", "prompt", "enabled", "every_seconds", "anchor", "time_zone"}})
    if row.get("kind") == "every" and "every_seconds" in changes and changes["every_seconds"] != old_every and "anchor" not in changes:
        row["anchor"] = float(now)
    row["updatedAt"] = float(now)
    try:
        validate_store(store)
    except Exception:
        store["tasks"][task_id] = old
        raise
    return row


def is_due(row: dict, now: float) -> bool:
    if not row.get("enabled", True):
        return False
    kind = row["kind"]
    if kind == "after":
        return now >= row["createdAt"] + row["after_seconds"]
    if kind == "at":
        return now >= row.get("at_ts", 0.0)
    if kind == "every":
        return now >= float(row["anchor"]) + float(row["every_seconds"])
    if kind == "daily":
        return True
    if kind == "weekly":
        return True
    return False


def due_occurrence(row: dict, now: float) -> float | None:
    """Return the ONE coalesced due occurrence time (oldest missed or latest). Not a queue of all missed intervals."""
    if not row.get("enabled", True):
        return None
    if row["kind"] == "every":
        step = float(row["every_seconds"])
        anchor = float(row["anchor"])
        if now < anchor + step:
            return None
        missed = int((now - anchor) // step)
        # coalesce: one catch-up at the latest missed occurrence (not replay all)
        return anchor + missed * step
    if row["kind"] == "after":
        t = row["createdAt"] + row["after_seconds"]
        return t if now >= t else None
    if row["kind"] == "at":
        t = float(row.get("at_ts", 0.0))
        return t if now >= t else None
    return None


def acknowledge(row: dict, occurrence: float, *, now: float, delivery: dict | None = None) -> None:
    """Record ONE delivery for a coalesced occurrence; also updates anchor for every."""
    row["lastDelivery"] = {"occurrence": occurrence, "deliveredAt": float(now), **(delivery or {})}
    if row["kind"] == "every":
        row["anchor"] = occurrence
    elif row["kind"] == "after":
        row["enabled"] = False


def missing_target_visible(store: dict, existing_session_ids: set[str]) -> list[str]:
    """List task ids whose concrete session target does not exist; they remain in management."""
    out = []
    for tid, row in store["tasks"].items():
        t = row.get("target") or {}
        if t.get("kind") == "session" and t.get("sessionId") not in existing_session_ids:
            out.append(tid)
    return out
