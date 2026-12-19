"""T-355 / D-142: unified append-only goal/task history (herness.history.r1).

One timeline per object_id (goal_id or task_id; legacy tq-* keys are kept as
task ids).  Entries: comment / action / revision / link / evidence.  Receipts
are separate append-only records; a comment is unread by a reader until a
receipt for that reader exists.  T-350/T-354 taskcomments.json comments remain
readable and can be migrated into this timeline (legacy ids and source=voice
are preserved).  No knowledge graph/inbox/agents/network.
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

SCHEMA = "herness.history.r1"
KINDS = ("comment", "action", "revision", "link", "evidence")
AUTHORS = ("owner", "agent", "worker", "lead")
SOURCES = ("typed", "voice")
POLICY = (
    "История только добавляется. Непрочитанные комментарии идут первыми; исполнитель "
    "обязан подтвердить каждый (acknowledged_comment_ids) до начала работы. Если новый "
    "комментарий меняет бриф/план — сначала измени их, затем работай; противоречие покажи."
)
_AT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


class TaskHistoryError(ValueError):
    """Unified history contract violation (fail-closed)."""


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _nonempty(value: object, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise TaskHistoryError(f"{where}: требуется непустая строка")
    return value


def _at(value: object, where: str) -> str:
    text = _nonempty(value, where)
    if not _AT_RE.match(text):
        raise TaskHistoryError(f"{where}: ожидалось UTC YYYY-MM-DDTHH:MM:SSZ")
    try:
        datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError as error:
        raise TaskHistoryError(f"{where}: некорректное время {text!r}") from error
    return text


def _exact(data: object, required: set[str], optional: set[str], where: str) -> dict:
    if not isinstance(data, dict):
        raise TaskHistoryError(f"{where}: ожидался объект")
    unknown = sorted(set(data) - required - optional)
    missing = sorted(required - set(data))
    if unknown or missing:
        raise TaskHistoryError(f"{where}: неизвестные {unknown}, отсутствуют {missing}")
    return data


@dataclass
class HistoryEntry:
    id: str
    object_id: str
    kind: str
    author: str
    at: str
    text: str
    ref: str = ""
    source: str = ""
    # T-371: provenance for bridged Inbox triage (raw envelope + decision refs).
    source_refs: list[str] = field(default_factory=list)

    def validate(self, where: str = "entry") -> None:
        _nonempty(self.id, f"{where}.id")
        _nonempty(self.object_id, f"{where}.object_id")
        if self.kind not in KINDS:
            raise TaskHistoryError(f"{where}.kind: ожидалось одно из {list(KINDS)}")
        if self.author not in AUTHORS:
            raise TaskHistoryError(f"{where}.author: ожидалось одно из {list(AUTHORS)}")
        _at(self.at, f"{where}.at")
        if not isinstance(self.text, str) or not self.text.strip():
            raise TaskHistoryError(f"{where}.text: требуется непустой текст")
        if not isinstance(self.ref, str):
            raise TaskHistoryError(f"{where}.ref: ожидалась строка")
        if self.source:
            if self.kind != "comment" or self.source not in SOURCES:
                raise TaskHistoryError(f"{where}.source: typed|voice только для comment")
            _nonempty(self.source, f"{where}.source")
        if self.kind == "comment" and not self.source:
            raise TaskHistoryError(f"{where}.source: comment требует typed|voice")
        if not isinstance(self.source_refs, list):
            raise TaskHistoryError(f"{where}.source_refs: ожидался список")
        for index, ref in enumerate(self.source_refs):
            _nonempty(ref, f"{where}.source_refs[{index}]")
        if len(set(self.source_refs)) != len(self.source_refs):
            raise TaskHistoryError(f"{where}.source_refs: повторяется ссылка")

    def as_dict(self) -> dict:
        result = {"id": self.id, "object_id": self.object_id, "kind": self.kind,
                  "author": self.author, "at": self.at, "text": self.text}
        if self.ref:
            result["ref"] = self.ref
        if self.source:
            result["source"] = self.source
        if self.source_refs:
            result["source_refs"] = list(self.source_refs)
        return result

    @classmethod
    def from_dict(cls, data: object, where: str = "entry") -> "HistoryEntry":
        raw = _exact(data, {"id", "object_id", "kind", "author", "at", "text"},
                     {"ref", "source", "source_refs"}, where)
        source_refs = raw.get("source_refs", [])
        if not isinstance(source_refs, list):
            raise TaskHistoryError(f"{where}.source_refs: ожидался список")
        if any(not isinstance(value, str) for value in source_refs):
            raise TaskHistoryError(f"{where}.source_refs: ожидались строки")
        for key in ("id", "object_id", "kind", "author", "at", "text"):
            value = raw[key]
            if not isinstance(value, str) or value.strip().lower() in ("none", "null"):
                raise TaskHistoryError(f"{where}.{key}: ожидалась строка, не null/None")
        for key in ("ref", "source"):
            if key in raw:
                value = raw[key]
                if not isinstance(value, str) or value.strip().lower() in ("none", "null"):
                    raise TaskHistoryError(f"{where}.{key}: ожидалась строка, не null/None")
        result = cls(
            id=raw["id"], object_id=raw["object_id"], kind=raw["kind"],
            author=raw["author"], at=raw["at"], text=raw["text"],
            ref=raw.get("ref", ""), source=raw.get("source", ""),
            source_refs=list(source_refs),
        )
        result.validate(where)
        return result


@dataclass
class HistoryReceipt:
    id: str
    entry_id: str
    reader: str
    at: str

    def validate(self, where: str = "receipt") -> None:
        _nonempty(self.id, f"{where}.id")
        _nonempty(self.entry_id, f"{where}.entry_id")
        _nonempty(self.reader, f"{where}.reader")
        _at(self.at, f"{where}.at")

    def as_dict(self) -> dict:
        return {"id": self.id, "entry_id": self.entry_id, "reader": self.reader, "at": self.at}

    @classmethod
    def from_dict(cls, data: object, where: str = "receipt") -> "HistoryReceipt":
        raw = _exact(data, {"id", "entry_id", "reader", "at"}, set(), where)
        result = cls(id=str(raw["id"]), entry_id=str(raw["entry_id"]),
                     reader=str(raw["reader"]), at=str(raw["at"]))
        result.validate(where)
        return result


@dataclass
class TaskHistoryStore:
    schema: str = SCHEMA
    revision: int = 0
    updated_at: str = ""
    updated_by: str = "owner"
    entries: list[HistoryEntry] = field(default_factory=list)
    receipts: list[HistoryReceipt] = field(default_factory=list)

    def validate(self) -> None:
        if self.schema != SCHEMA:
            raise TaskHistoryError(f"schema: ожидалось {SCHEMA}")
        if not isinstance(self.revision, int) or isinstance(self.revision, bool) or self.revision < 0:
            raise TaskHistoryError("revision: целое >= 0")
        if not isinstance(self.updated_at, str):
            raise TaskHistoryError("updated_at: ожидалась строка")
        if self.updated_at:
            _at(self.updated_at, "updated_at")
        _nonempty(self.updated_by, "updated_by")
        ids: set[str] = set()
        for index, entry in enumerate(self.entries):
            entry.validate(f"entries[{index}]")
            if entry.id in ids:
                raise TaskHistoryError(f"entries[{index}]: дублируется id {entry.id}")
            ids.add(entry.id)
        rids: set[str] = set()
        seen: set[tuple[str, str]] = set()
        for index, receipt in enumerate(self.receipts):
            receipt.validate(f"receipts[{index}]")
            if receipt.id in rids:
                raise TaskHistoryError(f"receipts[{index}]: дублируется id")
            rids.add(receipt.id)
            if receipt.entry_id not in ids:
                raise TaskHistoryError(f"receipts[{index}]: receipt для неизвестной записи")
            key = (receipt.entry_id, receipt.reader)
            if key in seen:
                raise TaskHistoryError(f"receipts[{index}]: повторный receipt читателя для записи")
            seen.add(key)

    def as_dict(self) -> dict:
        return {
            "schema": self.schema, "revision": self.revision,
            "updated_at": self.updated_at, "updated_by": self.updated_by,
            "entries": [e.as_dict() for e in self.entries],
            "receipts": [r.as_dict() for r in self.receipts],
        }

    @classmethod
    def from_dict(cls, data: object) -> "TaskHistoryStore":
        raw = _exact(data, {"schema", "revision", "updated_at", "updated_by", "entries", "receipts"},
                     set(), "root")
        if not isinstance(raw["entries"], list) or not isinstance(raw["receipts"], list):
            raise TaskHistoryError("entries/receipts: ожидались списки")
        result = cls(
            schema=str(raw["schema"]), revision=raw["revision"],
            updated_at=str(raw["updated_at"]), updated_by=str(raw["updated_by"]),
            entries=[HistoryEntry.from_dict(e, f"entries[{i}]") for i, e in enumerate(raw["entries"])],
            receipts=[HistoryReceipt.from_dict(r, f"receipts[{i}]") for i, r in enumerate(raw["receipts"])],
        )
        result.validate()
        return result

    @classmethod
    def empty(cls) -> "TaskHistoryStore":
        return cls()

    @classmethod
    def load(cls, path: str | Path, *, missing_ok: bool = True) -> "TaskHistoryStore":
        target = Path(path)
        if not target.exists():
            if missing_ok:
                return cls.empty()
            raise TaskHistoryError(f"{target}: история не найдена")
        try:
            data = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise TaskHistoryError(f"{target}: некорректная JSON ({error})") from error
        return cls.from_dict(data)

    def entries_for(self, object_id: str) -> list[HistoryEntry]:
        rows = [e for e in self.entries if e.object_id == object_id]
        rows.sort(key=lambda e: (e.at, e.id))
        return rows

    def comments_for(self, object_id: str) -> list[HistoryEntry]:
        return [e for e in self.entries_for(object_id) if e.kind == "comment"]

    def receipts_for(self, entry_id: str) -> list[HistoryReceipt]:
        return [r for r in self.receipts if r.entry_id == entry_id]

    def is_read(self, entry_id: str, reader: str) -> bool:
        return any(r.entry_id == entry_id and r.reader == reader for r in self.receipts)

    def unread_comments(self, object_id: str, reader: str) -> list[HistoryEntry]:
        return [e for e in self.comments_for(object_id)
                if e.author != reader and not self.is_read(e.id, reader)]

    def _assert_append_only(self, target: Path) -> None:
        if not target.exists():
            return
        old = self.load(target, missing_ok=False)
        old_entries = [e.as_dict() for e in old.entries]
        new_entries = [e.as_dict() for e in self.entries[:len(old_entries)]]
        if old_entries != new_entries:
            raise TaskHistoryError("append-only: существующие записи истории нельзя менять/удалять")
        old_receipts = [r.as_dict() for r in old.receipts]
        new_receipts = [r.as_dict() for r in self.receipts[:len(old_receipts)]]
        if old_receipts != new_receipts:
            raise TaskHistoryError("append-only: существующие receipts нельзя менять/удалять")
        if self.revision < old.revision:
            raise TaskHistoryError("revision: нельзя уменьшать")

    def save(self, path: str | Path) -> None:
        self.validate()
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        lock_path = target.with_name(target.name + ".lock")
        lock_fd = os.open(str(lock_path), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            if os.name == "nt":
                import msvcrt
                if os.fstat(lock_fd).st_size == 0:
                    os.write(lock_fd, b"\0")
                os.lseek(lock_fd, 0, os.SEEK_SET)
                msvcrt.locking(lock_fd, msvcrt.LK_LOCK, 1)
            else:
                import fcntl
                fcntl.flock(lock_fd, fcntl.LOCK_EX)
            # optimistic concurrency: under interprocess lock re-read current disk state;
            # stale writer (loaded old state, disk has newer entries) must fail typed, not overwrite.
            if target.exists():
                current = self.load(target, missing_ok=False)
                cur_entries = [e.as_dict() for e in current.entries]
                my_entries = [e.as_dict() for e in self.entries]
                if cur_entries != my_entries[:len(cur_entries)] or len(my_entries) < len(cur_entries):
                    raise TaskHistoryError("conflict: история изменена другим писателем (reload перед save)")
                cur_receipts = [r.as_dict() for r in current.receipts]
                my_receipts = [r.as_dict() for r in self.receipts]
                if cur_receipts != my_receipts[:len(cur_receipts)] or len(my_receipts) < len(cur_receipts):
                    raise TaskHistoryError("conflict: receipts изменены другим писателем")
                if current.revision > self.revision:
                    raise TaskHistoryError("conflict: revision отстала от диска")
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
        finally:
            try:
                if os.name == "nt":
                    import msvcrt
                    os.lseek(lock_fd, 0, os.SEEK_SET)
                    msvcrt.locking(lock_fd, msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(lock_fd, fcntl.LOCK_UN)
            finally:
                os.close(lock_fd)

    def append_entry(self, object_id: str, kind: str, author: str, text: str, *,
                     at: str | None = None, ref: str = "", source: str | None = None,
                     source_refs: list[str] | None = None,
                     entry_id: str | None = None,
                     known_object_ids: set[str] | None = None) -> HistoryEntry:
        self.validate()
        _nonempty(object_id, "object_id")
        if known_object_ids is not None and object_id not in known_object_ids:
            raise TaskHistoryError(f"{object_id}: неизвестный object_id (нет в целях/задачах)")
        if kind not in KINDS:
            raise TaskHistoryError(f"kind: ожидалось одно из {list(KINDS)}")
        if author not in AUTHORS:
            raise TaskHistoryError(f"author: ожидалось одно из {list(AUTHORS)}")
        if not isinstance(text, str) or not text.strip():
            raise TaskHistoryError("text: требуется непустой текст")
        timestamp = _at(at, "at") if at is not None else utc_now()
        existing = {e.id for e in self.entries}
        eid = entry_id or ("he-" + uuid.uuid4().hex[:12])
        if not isinstance(eid, str) or not eid.strip() or eid in existing:
            raise TaskHistoryError(f"id: пустой или уже существует {eid!r}")
        if kind == "comment":
            source_text = source if source is not None else "typed"
        else:
            if source not in (None, ""):
                raise TaskHistoryError("source допустим только для comment")
            source_text = ""
        entry = HistoryEntry(id=eid, object_id=object_id, kind=kind, author=author,
                             at=timestamp, text=text, ref=ref, source=source_text,
                             source_refs=list(source_refs or []))
        entry.validate("entry")
        self.entries.append(entry)
        self.revision += 1
        self.updated_at = timestamp
        self.updated_by = author
        self.validate()
        return entry

    def append_comment(self, object_id: str, author: str, text: str, *,
                       source: str = "typed", at: str | None = None, ref: str = "",
                       source_refs: list[str] | None = None,
                       entry_id: str | None = None,
                       known_object_ids: set[str] | None = None) -> HistoryEntry:
        return self.append_entry(object_id, "comment", author, text, at=at, ref=ref,
                                 source=source, source_refs=source_refs, entry_id=entry_id,
                                 known_object_ids=known_object_ids)

    def append_action(self, object_id: str, author: str, text: str, **kwargs) -> HistoryEntry:
        return self.append_entry(object_id, "action", author, text, **kwargs)

    def append_revision(self, object_id: str, author: str, text: str, **kwargs) -> HistoryEntry:
        return self.append_entry(object_id, "revision", author, text, **kwargs)

    def append_link(self, object_id: str, author: str, text: str, *, ref: str, **kwargs) -> HistoryEntry:
        return self.append_entry(object_id, "link", author, text, ref=ref, **kwargs)

    def append_evidence(self, object_id: str, author: str, text: str, *, ref: str, **kwargs) -> HistoryEntry:
        return self.append_entry(object_id, "evidence", author, text, ref=ref, **kwargs)

    def append_receipt(self, entry_id: str, reader: str, *, at: str | None = None) -> HistoryReceipt:
        self.validate()
        _nonempty(entry_id, "entry_id")
        _nonempty(reader, "reader")
        entry = next((e for e in self.entries if e.id == entry_id), None)
        if entry is None:
            raise TaskHistoryError(f"{entry_id}: запись истории не найдена")
        existing = next((r for r in self.receipts if r.entry_id == entry_id and r.reader == reader), None)
        if existing is not None:
            return existing
        timestamp = _at(at, "at") if at is not None else utc_now()
        ids = {r.id for r in self.receipts}
        rid = "hr-" + uuid.uuid4().hex[:12]
        while rid in ids:
            rid = "hr-" + uuid.uuid4().hex[:12]
        receipt = HistoryReceipt(id=rid, entry_id=entry_id, reader=reader, at=timestamp)
        receipt.validate("receipt")
        self.receipts.append(receipt)
        self.revision += 1
        self.updated_at = timestamp
        self.updated_by = reader
        self.validate()
        return receipt

    def mark_read(self, reader: str, entry_ids: list[str], *, at: str | None = None) -> list[HistoryReceipt]:
        out: list[HistoryReceipt] = []
        for entry_id in entry_ids:
            if any(r.entry_id == entry_id and r.reader == reader for r in self.receipts):
                continue
            out.append(self.append_receipt(entry_id, reader, at=at))
        return out


def migrate_legacy_comments(history: TaskHistoryStore, legacy, *,
                            known_object_ids: set[str] | None = None) -> list[HistoryEntry]:
    """Import T-350/T-354 taskcomments into history; preserve legacy ids and source=voice.

    Idempotent: an identical legacy comment already present is skipped; the same
    id with different content is a conflict (never silently rewritten).
    """
    added: list[HistoryEntry] = []
    existing = {e.id: e for e in history.entries}
    for thread in legacy.tasks:
        if known_object_ids is not None and thread.task_id not in known_object_ids:
            raise TaskHistoryError(f"{thread.task_id}: legacy task_id не в известных объектах")
        for comment in thread.comments:
            prior = existing.get(comment.id)
            if prior is not None:
                same = (prior.object_id == thread.task_id and prior.kind == "comment"
                        and prior.author == comment.author and prior.at == comment.at
                        and prior.text == comment.text
                        and (prior.source or "typed") == (comment.source or "typed"))
                if not same:
                    raise TaskHistoryError(f"legacy {comment.id}: конфликт с существующей записью истории")
                continue
            entry = HistoryEntry(
                id=comment.id, object_id=thread.task_id, kind="comment",
                author=comment.author, at=comment.at, text=comment.text,
                source=comment.source or "typed",
            )
            entry.validate("legacy entry")
            history.entries.append(entry)
            existing[entry.id] = entry
            added.append(entry)
            history.revision += 1
            if not history.updated_at or entry.at > history.updated_at:
                history.updated_at = entry.at
            history.updated_by = entry.author
    if added:
        history.validate()
    return added


def migrate_legacy_file(legacy_path: str | Path, history_path: str | Path, *,
                        apply: bool = False) -> dict:
    from .task_comments import TaskCommentsStore
    legacy = TaskCommentsStore.load(legacy_path)
    history = TaskHistoryStore.load(history_path)
    added = migrate_legacy_comments(history, legacy)
    if apply and added:
        history.save(history_path)
    return {
        "schema": "herness.history.migrate.v1",
        "legacy": str(legacy_path), "history": str(history_path),
        "applied": bool(apply and added), "added": [e.as_dict() for e in added],
        "added_count": len(added), "revision": history.revision,
    }


def build_context_pack(task: dict, *, history_entries: list[HistoryEntry] | list[dict],
                       unread_entries: list[HistoryEntry] | list[dict],
                       legacy_comments: list | None = None,
                       history_file: str | None = None) -> dict:
    """Executor pack: unread comments FIRST, then all task fields + full history."""
    def rows(items):
        return [x.as_dict() if isinstance(x, HistoryEntry) else dict(x) for x in items]
    unread = rows(unread_entries)
    history = rows(history_entries)
    legacy = rows(legacy_comments or [])
    comments = [e for e in history if e.get("kind") == "comment"]
    return {
        "unread_comments": unread,
        "unread_comment_ids": [e["id"] for e in unread],
        "task": task,
        "history": history,
        "comments": comments,
        "legacy_comments": legacy,
        "history_file": history_file or "",
        "comment_policy": POLICY,
        "ack_policy": (
            "До любого действия верни acknowledged_comment_ids со всеми unread_comment_ids. "
            "Если комментарий меняет бриф/план — сначала измени их, потом работай; "
            "противоречие покажи. Receipts записываются после ack."
        ),
        "latest_comment": (comments[-1] if comments else (legacy[-1] if legacy else None)),
        "conflict_notice": (
            "Проверь, противоречит ли новый комментарий старому брифу: приоритет у более "
            "нового комментария, но покажи сам факт конфликта."
            if unread or comments else ""
        ),
    }
