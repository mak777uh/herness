"""D-92 / T-352: automatic claim + append-only dispatch outbox.

The dispatcher only claims ready open tasks for herness-dev/room-ui and prepares
messages.  Sending and executing stay with lead/agents; no new agents, cells,
LLM calls or network are performed here.

T-352: the board claim and its outbox event are committed under the board
interprocess lock.  The event is derived deterministically from the claim
(task_id, owner, claimed_at); a crash after the board commit before the outbox
append is found by the read-only recovery probe and can be repaired explicitly
(``bin/task_outbox.py repair --apply``) without editing the board.
"""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .task_outbox import OutboxStore, default_outbox_path, make_claim_event
from .task_protocol import (
    ACTIVE_STATUSES, CLOSED_STATUSES, COST_ORDER, TaskBoard, TaskProtocolError,
    _board_lock,
)

AGENTS = ("herness-dev", "room-ui")
MAX_PER_AGENT = 1
CONSTRAINTS = (
    "работай в общем workspace; не создавай новых постоянных агентов/ячеек; "
    "не трогай активный root/GUI/историю/интейк владельца; S13/owner-gated — только владельцу; "
    "write/shell вне owner-gate не включать; ключи не печатать; массовых /ask нет"
)


def _priority(task) -> tuple:
    return (-task.impact, COST_ORDER[task.cost], -task.tie, task.id)


def _message(task, agent: str) -> str:
    ui_line = (
        f"UI-влияние: ui_impact={task.ui_impact} — {task.ui_note}\n"
        + (
            "Это UI-задача: обнови herness-ui и проверь сценарий как прокси-человек "
            "(клик/результат/скриншот), затем укажи ui_evidence в result.json. "
            "Закрыть PASS/PARTIAL без ui_evidence нельзя.\n"
            if task.ui_impact == "yes" else
            "UI не затронут по оценке создателя; если в работе окажется иначе — "
            "переклассифицируй задачу до закрытия и делай UI-срез.\n"
        )
    )
    return (
        f"Ты — {agent}. Автодиспетчер назначил тебе задачу {task.id} (owner={agent}, status=claimed).\n\n"
        f"Заголовок: {task.title}\n"
        f"Цель: {task.goal}\n"
        f"Acceptance: {task.acceptance}\n\n"
        f"{ui_line}"
        f"Ограничения: {CONSTRAINTS}.\n"
        f"Не переоткрывай/не дублируй задачу; если блокер — не закрывай её, сообщи причину и evidence.\n"
        f"По завершении: python bin/task_protocol.py finish lab/tasks/board.json {task.id} "
        f"--owner {agent} --result lab/tasks/{task.id}-result.json; "
        f"затем worklist --write. Evidence/limitations обязательны."
    )


def agent_quota_blocked(agent: str, board_path=None) -> str | None:
    """Return a reason if an agent is known to be quota-blocked (owner policy).

    The durable marker is an operator-owned file in the workspace:
    lab/tasks/agent-quota-blocked.<agent>.txt (or env
    HERNESS_AGENT_QUOTA_BLOCKED).  It applies only to this workspace's real
    board (lab/tasks/board.json), never to isolated test/temporary boards.
    """
    import os
    from pathlib import Path as _Path
    env = os.environ.get("HERNESS_AGENT_QUOTA_BLOCKED", "").strip()
    if agent in {piece.strip() for piece in env.split(",") if piece.strip()}:
        return "HERNESS_AGENT_QUOTA_BLOCKED"
    marker = _Path(__file__).resolve().parents[1] / "lab" / "tasks" / f"agent-quota-blocked.{agent}.txt"
    if not marker.exists():
        return None
    if board_path is not None:
        real_board = marker.parent / "board.json"
        try:
            if _Path(board_path).resolve().as_posix().lower() != real_board.resolve().as_posix().lower():
                return None
        except OSError:
            return marker.read_text(encoding="utf-8", errors="replace").strip() or "quota-blocked marker"
    return marker.read_text(encoding="utf-8", errors="replace").strip() or "quota-blocked marker"


def _plan_assignments(board: TaskBoard, agent_list: list[str], max_per_agent: int) -> list[dict]:
    """Claim ready open tasks in-memory and return assignment rows (no IO)."""
    board_path = None
    try:
        # Only the real workspace board is subject to operator quota markers.
        # Tests/temp boards pass through untouched.
        import inspect as _inspect
        callers = _inspect.stack()
        for frame in callers:
            if frame.function == "dispatch" and "board_path" in frame.frame.f_locals:
                board_path = frame.frame.f_locals.get("board_path")
                break
    except Exception:
        board_path = None
    blocked_reasons = {agent: agent_quota_blocked(agent, board_path=board_path) for agent in agent_list}
    agent_list = [agent for agent in agent_list if not blocked_reasons.get(agent)]

    done_ids = {task.id for task in board.tasks if task.status in CLOSED_STATUSES}
    candidates = [
        task for task in board.tasks
        if task.status == "open"
        and all(blocker in done_ids for blocker in task.blocked_by)
        and not task.question
        and task.ui_impact in ("yes", "no")
    ]
    candidates.sort(key=_priority)

    assignments: list[dict] = []
    # Не более max_per_agent активных на агента; claimed/running/review считаются.
    while candidates:
        progressed = False
        for agent in agent_list:
            if not candidates:
                break
            active = sum(
                1 for task in board.tasks
                if task.status in ACTIVE_STATUSES and task.owner == agent
            )
            if active >= max_per_agent:
                continue
            task = candidates[0]
            try:
                board.claim(task.id, agent)
            except TaskProtocolError:
                candidates.pop(0)
                continue
            candidates.pop(0)
            progressed = True
            assignments.append({
                "agent": agent,
                "task_id": task.id,
                "title": task.title,
                "goal": task.goal,
                "acceptance": task.acceptance,
                "owner": task.owner,
                "status": task.status,
                "prompt": _message(task, agent),
            })
        if not progressed:
            break
    return assignments


def _write_dispatch_file(path: Path, result: dict) -> None:
    # T-439/T-438 integration: stamp dispatch projection with board source revision/sha256 and
    # consistency counts so check_projection() can reject stale/legacy unstamped projections.
    board_path = path.parent / "board.json"
    try:
        from core.dispatch_projection import SCHEMA, board_stamp
        stamp = board_stamp(board_path)
        board_data = json.loads(board_path.read_text(encoding="utf-8"))
        live_open = sum(1 for t in (board_data.get("tasks") or []) if t.get("status") == "open")
        remaining = sum(1 for t in (board_data.get("tasks") or []) if t.get("status") == "open")
        result = dict(result)
        result["schema"] = SCHEMA
        result["source"] = stamp
        result["open"] = live_open
        result["remaining_open"] = remaining
    except Exception:
        # stamping best-effort only when board is readable; never mask original dispatch data
        pass
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def dispatch(
    board_path: str | Path,
    agents: Iterable[str] = AGENTS,
    max_per_agent: int = MAX_PER_AGENT,
    write: bool = True,
    outbox_path: str | Path | None = None,
) -> dict:
    """Claim ready open tasks and return assignments/messages.

    With write=True the whole claim plan is loaded, applied and saved under the
    board interprocess lock.  Only after the board commit is each deterministic
    claim.dispatch event appended to the outbox (append-only, outbox lock), then
    dispatch.json is written as a projection.  A crash in either window is
    detectable by recovery_probe and repairable with task_outbox.py.
    """
    if max_per_agent < 1:
        raise TaskProtocolError("max_per_agent: нужно >= 1")
    agent_list: list[str] = []
    for agent in agents:
        if not isinstance(agent, str) or not agent.strip():
            raise TaskProtocolError("agent: непустая строка")
        if agent not in agent_list:
            agent_list.append(agent)
    if not agent_list:
        raise TaskProtocolError("agents: нужен хотя бы один агент")

    if not write:
        board = TaskBoard.load(board_path)
        board.validate()
        assignments = _plan_assignments(board, agent_list, max_per_agent)
        return {
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "agents": agent_list,
            "max_per_agent": max_per_agent,
            "assignments": assignments,
            "remaining_open": sum(1 for task in board.tasks if task.status == "open"),
            "unclassified_open": [
                task.id for task in board.tasks
                if task.status == "open" and task.ui_impact not in ("yes", "no")
            ],
        }

    target = Path(outbox_path) if outbox_path is not None else default_outbox_path(board_path)
    with _board_lock(Path(board_path)):
        board = TaskBoard.load(board_path)
        board.validate()
        assignments = _plan_assignments(board, agent_list, max_per_agent)
        board.updated_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        result = {
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "agents": agent_list,
            "max_per_agent": max_per_agent,
            "assignments": assignments,
            "remaining_open": sum(1 for task in board.tasks if task.status == "open"),
            "unclassified_open": [
                task.id for task in board.tasks
                if task.status == "open" and task.ui_impact not in ("yes", "no")
            ],
        }
        # Commit the board first; only then append the outbox records.  A crash
        # before the board commit leaves open tasks/no phantom event; a crash
        # after it leaves a missing deterministic event that the probe finds.
        board.save_locked(board_path)
        outbox = OutboxStore.load(target)
        for item in assignments:
            task = board.task(item["task_id"])
            event = make_claim_event(task, item["agent"], message=item["prompt"])
            stored = outbox.append_event(event)
            item["event_id"] = stored["event_id"]
        result["outbox_file"] = str(target)
        dispatch_path = Path(board_path).parent / "dispatch.json"
        _write_dispatch_file(dispatch_path, result)
        result["dispatch_file"] = str(dispatch_path)
    return result
