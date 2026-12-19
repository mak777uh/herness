"""D-139 / T-350: append-only per-task comment threads.

Separate from the task board: ``taskcomments.json`` (``herness.taskcomments.r1``)
holds one chat-like thread per task. Comments are never rewritten in place;
``TaskCommentsStore.save`` additionally refuses to drop or mutate an existing
comment. UI and external agents use the same contract. No audio or STT service
is involved: ``source="voice"`` only records that the text arrived through the
system/browser dictation field.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "herness.taskcomments.r1"
SOURCES = ("typed", "voice")
AUTHORS = ("owner", "agent")
POLICY = (
    "Комментарии идут в порядке времени. Если новый комментарий противоречит старому "
    "брифу — приоритет у более нового, но факт конфликта показывается владельцу и "
    "исполнителю; нельзя молча терять ни одну сторону."
)
_AT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


class TaskCommentsError(ValueError):
    """Task comment thread contract violation (fail-closed)."""


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _nonempty(value: object, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise TaskCommentsError(f"{where}: требуется непустая строка")
    return value


def _parse_at(value: object, where: str) -> str:
    text = _nonempty(value, where)
    if not _AT_RE.match(text):
        raise TaskCommentsError(f"{where}: ожидался UTC ISO-время YYYY-MM-DDTHH:MM:SSZ")
    try:
        datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as error:
        raise TaskCommentsError(f"{where}: некорректное время {text!r}") from error
    return text


def _exact_keys(data: object, keys: set[str], where: str) -> dict:
    if not isinstance(data, dict):
        raise TaskCommentsError(f"{where}: ожидался объект")
    unknown = sorted(set(data) - keys)
    missing = sorted(keys - set(data))
    if unknown:
        raise TaskCommentsError(f"{where}: неизвестные поля {unknown}")
    if missing:
        raise TaskCommentsError(f"{where}: отсутствуют поля {missing}")
    return data


@dataclass
class TaskComment:
    id: str
    author: str
    at: str
    text: str
    source: str = "typed"

    def validate(self, where: str = "comment") -> None:
        if not isinstance(self.id, str) or not self.id.strip():
            raise TaskCommentsError(f"{where}.id: требуется непустая строка")
        if self.author not in AUTHORS:
            raise TaskCommentsError(f"{where}.author: ожидалось одно из {list(AUTHORS)}")
        _parse_at(self.at, f"{where}.at")
        if not isinstance(self.text, str) or not self.text.strip():
            raise TaskCommentsError(f"{where}.text: требуется непустой текст")
        if self.source not in SOURCES:
            raise TaskCommentsError(f"{where}.source: ожидалось одно из {list(SOURCES)}")

    def as_dict(self) -> dict:
        return {"id": self.id, "author": self.author, "at": self.at,
                "text": self.text, "source": self.source}

    @classmethod
    def from_dict(cls, data: object, where: str = "comment") -> "TaskComment":
        raw = _exact_keys(data, {"id", "author", "at", "text", "source"}, where)
        for key in ("id", "author", "at", "text", "source"):
            value = raw[key]
            if not isinstance(value, str) or value.strip().lower() in ("none", "null"):
                raise TaskCommentsError(f"{where}.{key}: ожидалась строка, не null/None")
        result = cls(
            id=raw["id"], author=raw["author"], at=raw["at"],
            text=raw["text"], source=raw["source"],
        )
        result.validate(where)
        return result


@dataclass
class TaskThread:
    task_id: str
    comments: list[TaskComment] = field(default_factory=list)

    def validate(self, where: str = "thread") -> None:
        if not isinstance(self.task_id, str) or not self.task_id.strip():
            raise TaskCommentsError(f"{where}.task_id: требуется непустая строка")
        seen: set[str] = set()
        previous_at: str | None = None
        for index, comment in enumerate(self.comments):
            cwhere = f"{where}.comments[{index}]"
            comment.validate(cwhere)
            if comment.id in seen:
                raise TaskCommentsError(f"{cwhere}.id: дублируется {comment.id}")
            seen.add(comment.id)
            if previous_at is not None and comment.at < previous_at:
                raise TaskCommentsError(
                    f"{cwhere}.at: комментарии должны идти в порядке времени ({comment.at} < {previous_at})"
                )
            previous_at = comment.at

    def as_dict(self) -> dict:
        return {"task_id": self.task_id, "comments": [c.as_dict() for c in self.comments]}

    @classmethod
    def from_dict(cls, data: object, where: str = "thread") -> "TaskThread":
        raw = _exact_keys(data, {"task_id", "comments"}, where)
        if not isinstance(raw["comments"], list):
            raise TaskCommentsError(f"{where}.comments: ожидался список")
        result = cls(task_id=str(raw["task_id"]),
                     comments=[TaskComment.from_dict(c, f"{where}.comments[{i}]")
                               for i, c in enumerate(raw["comments"])])
        result.validate(where)
        return result


@dataclass
class TaskCommentsStore:
    schema: str = SCHEMA
    revision: int = 0
    updated_at: str = ""
    updated_by: str = "owner"
    tasks: list[TaskThread] = field(default_factory=list)

    def validate(self) -> None:
        if self.schema != SCHEMA:
            raise TaskCommentsError(f"schema: ожидалось {SCHEMA}")
        if not isinstance(self.revision, int) or isinstance(self.revision, bool) or self.revision < 0:
            raise TaskCommentsError("revision: целое >= 0")
        if not isinstance(self.updated_at, str):
            raise TaskCommentsError("updated_at: ожидалась строка")
        if self.updated_at:
            _parse_at(self.updated_at, "updated_at")
        if self.updated_by not in AUTHORS:
            raise TaskCommentsError("updated_by: ожидалось owner/agent")
        task_ids: set[str] = set()
        comment_ids: set[str] = set()
        for index, thread in enumerate(self.tasks):
            thread.validate(f"tasks[{index}]")
            if thread.task_id in task_ids:
                raise TaskCommentsError(f"tasks[{index}]: дублируется task_id {thread.task_id}")
            task_ids.add(thread.task_id)
            for comment in thread.comments:
                if comment.id in comment_ids:
                    raise TaskCommentsError(f"tasks[{index}]: дублируется id комментария {comment.id}")
                comment_ids.add(comment.id)

    def as_dict(self) -> dict:
        return {
            "schema": self.schema, "revision": self.revision,
            "updated_at": self.updated_at, "updated_by": self.updated_by,
            "tasks": [thread.as_dict() for thread in self.tasks],
        }

    @classmethod
    def from_dict(cls, data: object) -> "TaskCommentsStore":
        raw = _exact_keys(data, {"schema", "revision", "updated_at", "updated_by", "tasks"}, "root")
        if not isinstance(raw["tasks"], list):
            raise TaskCommentsError("tasks: ожидался список")
        result = cls(
            schema=str(raw["schema"]),
            revision=raw["revision"],  # type: ignore[arg-type]
            updated_at=str(raw["updated_at"]),
            updated_by=str(raw["updated_by"]),
            tasks=[TaskThread.from_dict(t, f"tasks[{i}]") for i, t in enumerate(raw["tasks"])],
        )
        result.validate()
        return result

    @classmethod
    def empty(cls) -> "TaskCommentsStore":
        return cls()

    @classmethod
    def load(cls, path: str | Path, *, missing_ok: bool = True) -> "TaskCommentsStore":
        target = Path(path)
        if not target.exists():
            if missing_ok:
                return cls.empty()
            raise TaskCommentsError(f"{target}: файл комментариев не найден")
        raw = target.read_bytes()
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError) as error:
            raise TaskCommentsError(f"{target}: некорректная JSON ({error})") from error
        return cls.from_dict(data)

    def comments_for(self, task_id: str) -> list[TaskComment]:
        for thread in self.tasks:
            if thread.task_id == task_id:
                return list(thread.comments)
        return []

    def known_task_ids(self) -> set[str]:
        return {thread.task_id for thread in self.tasks if thread.comments}

    def _assert_append_only(self, target: Path) -> None:
        """Refuse to rewrite/drop an existing comment (old bytes may differ only by append)."""
        if not target.exists():
            return
        old = self.load(target, missing_ok=False)
        old_by_id = {thread.task_id: thread for thread in old.tasks}
        new_by_id = {thread.task_id: thread for thread in self.tasks}
        for task_id, old_thread in old_by_id.items():
            new_thread = new_by_id.get(task_id)
            if new_thread is None:
                raise TaskCommentsError(f"append-only: задача {task_id} потеряна")
            old_comments = [c.as_dict() for c in old_thread.comments]
            new_comments = [c.as_dict() for c in new_thread.comments[:len(old_comments)]]
            if old_comments != new_comments:
                raise TaskCommentsError(f"append-only: комментарии задачи {task_id} нельзя менять/удалять")
        if self.revision < old.revision:
            raise TaskCommentsError("revision: нельзя уменьшать")

    def save(self, path: str | Path) -> None:
        self.validate()
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        self._assert_append_only(target)
        payload = (json.dumps(self.as_dict(), ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        fd, temp_name = tempfile.mkstemp(prefix=target.name + ".", suffix=".tmp", dir=str(target.parent))
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, target)
        except BaseException:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
            raise

    def append(self, task_id: str, author: str, text: str, *, source: str = "typed",
               at: str | None = None, comment_id: str | None = None,
               known_task_ids: set[str] | None = None) -> TaskComment:
        self.validate()
        _nonempty(task_id, "task_id")
        if known_task_ids is not None and task_id not in known_task_ids:
            raise TaskCommentsError(f"{task_id}: неизвестный task_id (нет в известных задачах)")
        if author not in AUTHORS:
            raise TaskCommentsError(f"author: ожидалось одно из {list(AUTHORS)}")
        if source not in SOURCES:
            raise TaskCommentsError(f"source: ожидалось одно из {list(SOURCES)}")
        if not isinstance(text, str) or not text.strip():
            raise TaskCommentsError("text: требуется непустой текст")
        timestamp = _parse_at(at, "at") if at is not None else utc_now()
        thread = next((t for t in self.tasks if t.task_id == task_id), None)
        if thread is None:
            thread = TaskThread(task_id=task_id)
            self.tasks.append(thread)
        if thread.comments and timestamp < thread.comments[-1].at:
            raise TaskCommentsError(
                f"at: новый комментарий раньше последнего ({timestamp} < {thread.comments[-1].at})"
            )
        existing = {c.id for t in self.tasks for c in t.comments}
        cid = comment_id or ("tc-" + uuid.uuid4().hex[:12])
        if not isinstance(cid, str) or not cid.strip() or cid in existing:
            raise TaskCommentsError(f"id: пустой или уже существует {cid!r}")
        comment = TaskComment(id=cid, author=author, at=timestamp, text=text, source=source)
        comment.validate("comment")
        thread.comments.append(comment)
        self.revision += 1
        self.updated_at = timestamp
        self.updated_by = author
        self.validate()
        return comment


def build_context_pack(task: dict, comments: list[TaskComment | dict]) -> dict:
    """Executor context pack: all task fields + every comment in chronological order."""
    rows = [c.as_dict() if isinstance(c, TaskComment) else dict(c) for c in comments]
    latest = rows[-1] if rows else None
    return {
        "task": task,
        "comments": rows,
        "latest_comment": latest,
        "comment_policy": POLICY,
        "conflict_notice": (
            "Проверь, противоречит ли новый комментарий старому брифу: приоритет у более "
            "нового комментария, но покажи сам факт конфликта."
            if rows else ""
        ),
    }
