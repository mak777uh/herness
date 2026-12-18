"""D-92: автоматическое распределение open-задач доски между двумя постоянными агентами.

Диспетчер только назначает (claim) готовые open-задачи herness-dev/room-ui и
готовит сообщения владельцам. Отправка сообщений и выполнение — у lead/агентов;
никаких новых агентов, ячеек и LLM внутри скрипта нет.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .task_protocol import (
    ACTIVE_STATUSES, CLOSED_STATUSES, COST_ORDER, TaskBoard, TaskProtocolError,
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


def dispatch(
    board_path: str | Path,
    agents: Iterable[str] = AGENTS,
    max_per_agent: int = MAX_PER_AGENT,
    write: bool = True,
) -> dict:
    """Назначить round-robin готовые open-задачи; вернуть assignments/messages."""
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

    board = TaskBoard.load(board_path)
    board.validate()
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
    if write:
        board.save(board_path)
        dispatch_path = Path(board_path).parent / "dispatch.json"
        tmp = dispatch_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, dispatch_path)
        result["dispatch_file"] = str(dispatch_path)
    return result
