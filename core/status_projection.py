"""T-501 P3: pure Herness agent/subagent/task status projection from board + assignments.

Read-only projection (DSH session-projection/status idea): clients see derived status
from durable records; nothing here mutates the board or assignments.
"""
from __future__ import annotations
import json
from pathlib import Path
from dataclasses import dataclass, asdict

KNOWN_EXECUTORS = ("executor-code", "executor-ui", "executor-research")

@dataclass
class AgentProjection:
    executor: str
    status: str            # busy | idle | unknown
    task_id: str | None = None
    assignment_id: str | None = None
    last_event: str | None = None
    last_at: str | None = None
    closed_count: int = 0

    def to_dict(self) -> dict: return asdict(self)

@dataclass
class TaskProjection:
    task_id: str
    title: str = ""
    status: str = "unknown"
    owner: str | None = None
    verdict: str | None = None

    def to_dict(self) -> dict: return asdict(self)

def _load_assignments(path: str | Path) -> list[dict]:
    p = Path(path)
    if not p.exists(): return []
    rows = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try: rows.append(json.loads(line))
            except ValueError: continue
    return rows

def project_agents(assignments: list[dict] | str | Path) -> list[AgentProjection]:
    rows = _load_assignments(assignments) if isinstance(assignments, (str, Path)) else list(assignments)
    active: dict[str, dict] = {}
    last: dict[str, dict] = {}
    closed: dict[str, int] = {}
    names: list[str] = list(KNOWN_EXECUTORS)
    for r in rows:
        name = r.get("executor")
        if not name: continue
        if name not in names: names.append(name)
        last[name] = r
        if r.get("event") == "closed":
            closed[name] = closed.get(name, 0) + 1
            if active.get(name, {}).get("task_id") == r.get("task_id"):
                active.pop(name, None)
        elif r.get("event") == "claimed" or r.get("assigned") is True:
            # latest claim wins (a new assignment supersedes the previous active claim;
            # the last assigned/claimed event is the source of truth for what is being worked on).
            active[name] = r
    out = []
    for n in names:
        a = active.get(n); l = last.get(n, {})
        if a:
            out.append(AgentProjection(n, "busy", a.get("task_id"), a.get("assignment_id"), l.get("event"), l.get("claimed_at") or l.get("assigned_at") or l.get("closed_at"), closed.get(n, 0)))
        else:
            out.append(AgentProjection(n, "idle", None, None, l.get("event"), l.get("closed_at") or l.get("assigned_at"), closed.get(n, 0)))
    return out

def project_tasks(board: dict | list) -> list[TaskProjection]:
    tasks = board.get("tasks", []) if isinstance(board, dict) else board
    out = []
    for t in tasks:
        if isinstance(t, str): out.append(TaskProjection(t)); continue
        out.append(TaskProjection(str(t.get("id", "")), str(t.get("title", "")), str(t.get("status", "unknown")), t.get("owner"), t.get("verdict")))
    return out

def project(board_path: str | Path, assignments_path: str | Path) -> dict:
    board = json.loads(Path(board_path).read_text(encoding="utf-8"))
    tasks = project_tasks(board)
    return {"schema": "herness.status-projection.v1", "agents": [a.to_dict() for a in project_agents(assignments_path)], "tasks": [t.to_dict() for t in tasks],
            "summary": {"tasks": len(tasks), "claimed": sum(1 for t in tasks if t.status == "claimed"), "done": sum(1 for t in tasks if t.status == "done"), "open": sum(1 for t in tasks if t.status == "open")}}
