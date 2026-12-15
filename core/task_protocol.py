"""Контракт задачи и вердикта (D-101).

Задача — не «сделано» в прозе, а запись с объявленным критерием,
свидетельством, вердиктом и границей. Правила проверяются машинно;
отчёт без вердикта не закрывает задачу.

Заимствовано у Morphogenesis (AGENTS.md, PROTOCOL.md, AUTONOMY.md), но
адаптировано к харнессу: вердикт — из закрытого словаря, доказательство —
артефакт/команда, а не пересказ; «не измерено» и «измерять нечего» различны.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "herness.tasks.v1"
STATUSES = ("open", "claimed", "running", "review", "done", "blocked")
ACTIVE_STATUSES = ("claimed", "running", "review")
KINDS = ("research", "experiment", "build", "fix", "review", "decision")
COSTS = ("S", "M", "L")
COST_ORDER = {name: index for index, name in enumerate(COSTS)}
VERDICTS = ("PASS", "FAIL", "PARTIAL", "VOID", "N-A", "UNKNOWN")
DONE_VERDICTS = ("PASS", "FAIL", "PARTIAL", "VOID", "N-A")
EVIDENCE_KINDS = ("command", "test", "ci", "file", "report", "prereg", "question", "log")


class TaskProtocolError(ValueError):
    """Задача/вердикт нарушает контракт: это отказ, а не замечание."""


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _text(value: object, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise TaskProtocolError(f"{where}: требуется непустая строка")
    return value.strip()


def _optional_text(value: object, where: str) -> str | None:
    if value is None:
        return None
    return _text(value, where)


@dataclass(frozen=True)
class Evidence:
    """Свидетельство: команда с rc, файл с sha256 или ссылка на отчёт."""

    kind: str
    ref: str
    rc: int | None = None
    sha256: str | None = None

    def validate(self, where: str = "evidence") -> None:
        if self.kind not in EVIDENCE_KINDS:
            raise TaskProtocolError(f"{where}.kind: неизвестный вид {self.kind!r}")
        _text(self.ref, f"{where}.ref")
        if self.rc is not None:
            if isinstance(self.rc, bool) or not isinstance(self.rc, int):
                raise TaskProtocolError(f"{where}.rc: ожидалось целое или null")
        if self.kind in ("command", "test", "ci") and self.rc is None:
            raise TaskProtocolError(f"{where}: для {self.kind} обязателен rc")
        if self.sha256 is not None and not re.fullmatch(r"[0-9a-f]{64}", self.sha256):
            raise TaskProtocolError(f"{where}.sha256: ожидался sha256")

    def as_dict(self) -> dict:
        result = {"kind": self.kind, "ref": self.ref}
        if self.rc is not None:
            result["rc"] = self.rc
        if self.sha256 is not None:
            result["sha256"] = self.sha256
        return result

    @classmethod
    def from_dict(cls, data: object, where: str = "evidence") -> "Evidence":
        if not isinstance(data, dict):
            raise TaskProtocolError(f"{where}: ожидался объект")
        return cls(
            kind=str(data.get("kind", "")),
            ref=str(data.get("ref", "")),
            rc=data.get("rc"),
            sha256=data.get("sha256"),
        )


@dataclass
class Task:
    """Одна задача общего списка."""

    id: str
    title: str
    kind: str
    goal: str
    acceptance: str
    status: str = "open"
    owner: str | None = None
    impact: int = 3
    cost: str = "M"
    tie: int = 0
    created_at: str = field(default_factory=utc_now)
    claimed_at: str | None = None
    finished_at: str | None = None
    prereg: str | None = None
    verdict: str | None = None
    evidence: tuple[Evidence, ...] = ()
    limitations: str | None = None
    reason: str | None = None
    question: str | None = None
    controls: dict | None = None
    trace_id: str | None = None
    blocked_by: tuple[str, ...] = ()

    def validate(self) -> None:
        if not re.fullmatch(r"T-\d{3,}", self.id):
            raise TaskProtocolError(f"task.id: ожидался T-NNN, получено {self.id!r}")
        _text(self.title, f"{self.id}.title")
        if self.kind not in KINDS:
            raise TaskProtocolError(f"{self.id}.kind: неизвестный вид {self.kind!r}")
        _text(self.goal, f"{self.id}.goal")
        _text(self.acceptance, f"{self.id}.acceptance")
        if self.status not in STATUSES:
            raise TaskProtocolError(f"{self.id}.status: неизвестный статус {self.status!r}")
        if isinstance(self.impact, bool) or not isinstance(self.impact, int) or not 1 <= self.impact <= 5:
            raise TaskProtocolError(f"{self.id}.impact: ожидалось 1..5")
        if self.cost not in COSTS:
            raise TaskProtocolError(f"{self.id}.cost: ожидалось S/M/L")
        if isinstance(self.tie, bool) or not isinstance(self.tie, int):
            raise TaskProtocolError(f"{self.id}.tie: ожидалось целое")
        _text(self.created_at, f"{self.id}.created_at")
        if self.owner is not None:
            _text(self.owner, f"{self.id}.owner")
        for field_name in ("claimed_at", "finished_at", "prereg", "verdict", "limitations", "reason",
                           "question", "trace_id"):
            if getattr(self, field_name) is not None:
                _text(getattr(self, field_name), f"{self.id}.{field_name}")
        if self.verdict is not None and self.verdict not in VERDICTS:
            raise TaskProtocolError(f"{self.id}.verdict: неизвестный вердикт {self.verdict!r}")
        if self.status == "open":
            if any(value is not None for value in (self.owner, self.claimed_at, self.finished_at, self.verdict,
                                                   self.limitations, self.reason, self.question)):
                raise TaskProtocolError(f"{self.id}: open-задача не может иметь владельца/вердикт/причину/вопрос")
            if self.evidence:
                raise TaskProtocolError(f"{self.id}: open-задача не может иметь свидетельства")
        elif self.status in ACTIVE_STATUSES:
            if not self.owner or not self.claimed_at:
                raise TaskProtocolError(f"{self.id}: активная задача требует owner и claimed_at")
            if self.verdict or self.finished_at:
                raise TaskProtocolError(f"{self.id}: активная задача не может иметь verdict/finished_at")
            if self.kind == "experiment" and not self.prereg:
                raise TaskProtocolError(f"{self.id}: experiment требует prereg до работы")
        elif self.status == "blocked":
            if not self.question:
                raise TaskProtocolError(f"{self.id}: blocked требует question")
            if self.verdict or self.finished_at:
                raise TaskProtocolError(f"{self.id}: blocked не может иметь verdict/finished_at")
            if self.owner is not None and not self.claimed_at:
                raise TaskProtocolError(f"{self.id}: owner у blocked требует claimed_at")
        elif self.status == "done":
            if not self.owner or not self.claimed_at or not self.finished_at:
                raise TaskProtocolError(f"{self.id}: done требует owner, claimed_at и finished_at")
            if self.verdict not in DONE_VERDICTS:
                raise TaskProtocolError(
                    f"{self.id}: закрывающий вердикт — одно из {DONE_VERDICTS}; "
                    f"UNKNOWN/пусто оставляют задачу открытой или blocked"
                )
            if not self.limitations:
                raise TaskProtocolError(f"{self.id}: закрытие без limitations запрещено")
            if not self.evidence:
                raise TaskProtocolError(f"{self.id}: закрытие без evidence запрещено")
            for index, item in enumerate(self.evidence):
                item.validate(f"{self.id}.evidence[{index}]")
            if self.verdict in ("VOID", "N-A", "PARTIAL") and not self.reason:
                raise TaskProtocolError(f"{self.id}: {self.verdict} требует reason")
            if self.verdict == "PASS" and not any(
                (item.kind in ("command", "test", "ci") and item.rc == 0)
                or (item.kind in ("file", "report") and item.sha256)
                for item in self.evidence
            ):
                raise TaskProtocolError(
                    f"{self.id}: PASS требует успешную команду/тест/CI (rc=0) или файл/отчёт с sha256"
                )
            if self.kind == "experiment":
                if not self.prereg:
                    raise TaskProtocolError(f"{self.id}: experiment закрыт без prereg")
                if not isinstance(self.controls, dict):
                    raise TaskProtocolError(f"{self.id}: experiment требует controls")
                for key in ("fires", "silent", "specific"):
                    value = self.controls.get(key)
                    if not value:
                        raise TaskProtocolError(f"{self.id}: experiment требует controls.{key}")
        for blocker in self.blocked_by:
            _text(blocker, f"{self.id}.blocked_by")

    def as_dict(self) -> dict:
        result = {
            "id": self.id,
            "title": self.title,
            "kind": self.kind,
            "goal": self.goal,
            "acceptance": self.acceptance,
            "status": self.status,
            "owner": self.owner,
            "impact": self.impact,
            "cost": self.cost,
            "tie": self.tie,
            "created_at": self.created_at,
            "claimed_at": self.claimed_at,
            "finished_at": self.finished_at,
            "prereg": self.prereg,
            "verdict": self.verdict,
            "evidence": [item.as_dict() for item in self.evidence],
            "limitations": self.limitations,
            "reason": self.reason,
            "question": self.question,
            "controls": self.controls,
            "trace_id": self.trace_id,
            "blocked_by": list(self.blocked_by),
        }
        return result

    @classmethod
    def from_dict(cls, data: object) -> "Task":
        if not isinstance(data, dict):
            raise TaskProtocolError("task: ожидался объект")
        evidence_data = data.get("evidence") or []
        if not isinstance(evidence_data, list):
            raise TaskProtocolError("task.evidence: ожидался список")
        blocked = data.get("blocked_by") or []
        if not isinstance(blocked, list):
            raise TaskProtocolError("task.blocked_by: ожидался список")
        return cls(
            id=str(data.get("id", "")),
            title=str(data.get("title", "")),
            kind=str(data.get("kind", "")),
            goal=str(data.get("goal", "")),
            acceptance=str(data.get("acceptance", "")),
            status=str(data.get("status", "open")),
            owner=data.get("owner"),
            impact=data.get("impact", 3),
            cost=str(data.get("cost", "M")),
            tie=data.get("tie", 0),
            created_at=str(data.get("created_at", "")),
            claimed_at=data.get("claimed_at"),
            finished_at=data.get("finished_at"),
            prereg=data.get("prereg"),
            verdict=data.get("verdict"),
            evidence=tuple(Evidence.from_dict(item) for item in evidence_data),
            limitations=data.get("limitations"),
            reason=data.get("reason"),
            question=data.get("question"),
            controls=data.get("controls"),
            trace_id=data.get("trace_id"),
            blocked_by=tuple(str(item) for item in blocked),
        )


@dataclass
class TaskBoard:
    """Общий список задач. chosen: next() — код, а не ручной выбор."""

    schema: str = SCHEMA
    updated_at: str = field(default_factory=utc_now)
    tasks: list[Task] = field(default_factory=list)

    def validate(self) -> None:
        if self.schema != SCHEMA:
            raise TaskProtocolError(f"board.schema: ожидался {SCHEMA}")
        _text(self.updated_at, "board.updated_at")
        seen: set[str] = set()
        for task in self.tasks:
            task.validate()
            if task.id in seen:
                raise TaskProtocolError(f"board: дубль id {task.id}")
            seen.add(task.id)

    def task(self, task_id: str) -> Task:
        for item in self.tasks:
            if item.id == task_id:
                return item
        raise TaskProtocolError(f"нет задачи {task_id}")

    def next_task(self) -> Task | None:
        done_ids = {task.id for task in self.tasks if task.status == "done"}
        candidates = []
        for task in self.tasks:
            if task.status != "open":
                continue
            if any(blocker not in done_ids for blocker in task.blocked_by):
                continue
            candidates.append(task)
        if not candidates:
            return None
        candidates.sort(key=lambda task: (-task.impact, COST_ORDER[task.cost], -task.tie, task.id))
        return candidates[0]

    def claim(self, task_id: str, owner: str) -> Task:
        _text(owner, "owner")
        task = self.task(task_id)
        if task.status != "open":
            raise TaskProtocolError(f"{task_id}: claim возможен только из open, сейчас {task.status}")
        if task.question:
            raise TaskProtocolError(f"{task_id}: открытый вопрос мешает claim")
        task.owner = owner
        task.status = "claimed"
        task.claimed_at = utc_now()
        self.updated_at = utc_now()
        try:
            task.validate()
        except Exception:
            task.owner = None
            task.status = "open"
            task.claimed_at = None
            raise
        return task

    def finish(self, task_id: str, owner: str, result: dict) -> Task:
        _text(owner, "owner")
        task = self.task(task_id)
        if task.status not in ACTIVE_STATUSES:
            raise TaskProtocolError(f"{task_id}: finish возможен только из активной задачи")
        if task.owner != owner:
            raise TaskProtocolError(f"{task_id}: владелец {owner!r} не совпадает с {task.owner!r}")
        if not isinstance(result, dict):
            raise TaskProtocolError("result: ожидался объект")
        evidence_data = result.get("evidence") or []
        if not isinstance(evidence_data, list):
            raise TaskProtocolError("result.evidence: ожидался список")
        task.verdict = result.get("verdict")
        task.evidence = tuple(Evidence.from_dict(item) for item in evidence_data)
        task.limitations = result.get("limitations")
        task.reason = result.get("reason")
        task.prereg = result.get("prereg", task.prereg)
        task.controls = result.get("controls", task.controls)
        task.finished_at = result.get("finished_at") or utc_now()
        task.status = "done"
        self.updated_at = utc_now()
        try:
            task.validate()
        except Exception:
            # Не оставлять полузакрытую задачу: откатываем закрывающие поля.
            task.status = "claimed"
            task.verdict = None
            task.evidence = ()
            task.finished_at = None
            task.limitations = None
            task.reason = None
            raise
        return task

    def as_dict(self) -> dict:
        return {
            "schema": self.schema,
            "updated_at": self.updated_at,
            "tasks": [task.as_dict() for task in self.tasks],
        }

    @classmethod
    def from_dict(cls, data: object) -> "TaskBoard":
        if not isinstance(data, dict):
            raise TaskProtocolError("board: ожидался объект")
        tasks = data.get("tasks")
        if not isinstance(tasks, list):
            raise TaskProtocolError("board.tasks: ожидался список")
        return cls(
            schema=str(data.get("schema", SCHEMA)),
            updated_at=str(data.get("updated_at", utc_now())),
            tasks=[Task.from_dict(item) for item in tasks],
        )

    @classmethod
    def load(cls, path: str | Path) -> "TaskBoard":
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

    def save(self, path: str | Path) -> None:
        self.validate()
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        temp = target.with_suffix(target.suffix + ".tmp")
        temp.write_text(json.dumps(self.as_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp.replace(target)
