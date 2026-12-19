"""T-441 (N-PY-04/18/19) unified archive-aware blocked_by resolver + executor registry/skipped reasons.

resolve_blockers(task, active_tasks, archived_tasks): blocker ID satisfied if an active task with
status in done/accepted/verified/closed is found, or the same ID in the archive has status done/
accepted/verified/closed (closed PASS counts satisfied); blocked/rejected/needs_revision or missing
ID stays unresolved (fail-closed)."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Iterable

SATISFIED_STATUSES = ("done", "accepted", "verified", "closed")

def _by_id(tasks: Iterable[Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for t in tasks or []:
        if isinstance(t, dict) and t.get("id"):
            out[str(t["id"])] = t
        elif hasattr(t, "id"):
            out[str(t.id)] = t
    return out

def _get(t: Any, key: str, default=None):
    if isinstance(t, dict):
        return t.get(key, default)
    return getattr(t, key, default)

def resolve_blockers(task: Any, active_tasks: Iterable[Any], archived_tasks: Iterable[Any] = ()) -> dict:
    """Returns {unresolved:[ids], satisfied:[ids], detail:{id: {...status, where}}}."""
    active = _by_id(active_tasks); archived = _by_id(archived_tasks)
    blocked_by = _get(task, "blocked_by", ()) or ()
    unresolved: list[str] = []; satisfied: list[str] = []; detail: dict[str, dict] = {}
    for raw in blocked_by:
        bid = str(raw)
        found = active.get(bid)
        where = "active"
        if found is None:
            found = archived.get(bid); where = "archive"
        status = str(_get(found, "status", "") or "").lower() if found is not None else ""
        if found is not None and status in SATISFIED_STATUSES:
            satisfied.append(bid); detail[bid] = {"status": status, "where": where, "satisfied": True}
        else:
            unresolved.append(bid); detail[bid] = {"status": status or "missing", "where": where, "satisfied": False}
    return {"unresolved": unresolved, "satisfied": satisfied, "detail": detail, "blocked": bool(unresolved)}

def load_archive_tasks(archive_dir: str | Path) -> list[dict]:
    out: list[dict] = []
    d = Path(archive_dir)
    if not d.is_dir():
        return out
    for f in sorted(d.glob("*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        tasks = data.get("tasks") if isinstance(data, dict) else data
        if isinstance(tasks, list):
            out.extend(t for t in tasks if isinstance(t, dict))
    return out

DECLARED_EXECUTORS_FALLBACK = ("executor-code", "executor-ui", "executor-research")

def declared_executors(executors_path: str | Path | None = None) -> list[str]:
    """Explicit allowed executor agent names from lab/tasks/executors.json (+ legacy AGENTS names)."""
    names = ["herness-dev", "room-ui"]
    if executors_path is not None and Path(executors_path).is_file():
        try:
            data = json.loads(Path(executors_path).read_text(encoding="utf-8"))
            for e in data.get("executors") or []:
                n = e.get("name") if isinstance(e, dict) else None
                if n and n not in names:
                    names.append(n)
        except Exception:
            pass
    else:
        for n in DECLARED_EXECUTORS_FALLBACK:
            if n not in names:
                names.append(n)
    return names

def executor_allowed(agent: str, executors_path: str | Path | None = None) -> bool:
    return agent in declared_executors(executors_path)

def skipped_agent_reason(agent: str, *, allowed: Iterable[str] | None = None, disabled: Iterable[str] = (), quota_blocked: str | None = None) -> dict | None:
    """Structured skip reason: unknown | disabled | quota | None (not skipped)."""
    allowed_set = set(allowed) if allowed is not None else set(declared_executors())
    if agent not in allowed_set:
        return {"agent": agent, "reason": "unknown", "detail": "not in declared executor registry"}
    if agent in set(disabled):
        return {"agent": agent, "reason": "disabled", "detail": "disabled by caller config"}
    if quota_blocked:
        return {"agent": agent, "reason": "quota", "detail": str(quota_blocked)}
    return None
