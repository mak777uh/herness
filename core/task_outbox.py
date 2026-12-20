"""T-346 slice 2 / T-352: append-only claim dispatcher outbox.

The board is the source of truth.  Every active claim has a deterministic
``claim.dispatch`` event derived from ``(task_id, owner, claimed_at)``.  The
outbox is an append-only JSONL log of those events plus idempotent ack records.
A crash between board commit and outbox append (or before dispatch.json) is
discoverable by the read-only probe and repairable by explicitly appending the
same deterministic event.  No external delivery, LLM, agent launch or network is
implemented here; ``deliver`` only returns the idempotent payload for lead's
existing send path.
"""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .task_protocol import ACTIVE_STATUSES, Task, TaskBoard, TaskProtocolError, _board_lock

OUTBOX_SCHEMA = "herness.taskdispatch.outbox.v1"
EVENT_KIND = "claim.dispatch"
ACK_KIND = "claim.ack"


class OutboxError(ValueError):
    """Append-only outbox contract violation (fail-closed)."""


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def default_outbox_path(board_path: str | Path) -> Path:
    board = Path(board_path)
    return board.with_name(board.stem + ".outbox.jsonl")


def claim_event_id(task_id: str, owner: str, claimed_at: str) -> str:
    """Stable event id: same claim fields always produce the same id."""
    material = "\n".join(("herness.taskdispatch.claim.v1", task_id, owner, claimed_at))
    return "evt-" + hashlib.sha256(material.encode("utf-8")).hexdigest()


def ack_id_for(event_id: str) -> str:
    return "ack-" + event_id


def _board_fingerprint(board: TaskBoard) -> dict[str, str]:
    # Compare stored dispatch identity only, not live payload/title drift.
    return {
        claim_event_id(t.id, t.owner, t.claimed_at): hashlib.sha256(
            (t.id + "\n" + t.owner + "\n" + t.claimed_at).encode("utf-8")
        ).hexdigest()
        for t in [*board.tasks, *board._archive_tasks]
        if t.owner and t.claimed_at
    }


def _historical_record_ids(board_path: str | Path) -> set[str]:
    """T-424 audit is an append log; use it to recognize old dispatch events.

    Absence is UNKNOWN, not permission to classify historical events as orphans.
    Malformed audit is an error: don't guess around an inconsistent witness.
    """
    path = Path(board_path).with_name(Path(board_path).stem + "-evidence" + ".corrections.jsonl")
    if not path.exists():
        return set()
    ids: set[str] = set()
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except ValueError as exc:
            raise OutboxError(f"{path}:{lineno}: invalid audit: {exc}") from exc
        if not isinstance(r, dict) or r.get("schema") != "herness.board-history.v1" or not isinstance(r.get("events"), dict):
            raise OutboxError(f"{path}:{lineno}: invalid board history record")
        for key, value in r["events"].items():
            if not isinstance(key, str) or not isinstance(value, dict) or not isinstance(value.get("claim_identity"), str):
                raise OutboxError(f"{path}:{lineno}: invalid history fingerprint")
            ids.add(hashlib.sha256(key.encode("utf-8")).hexdigest())
    return ids


def _text(value: object, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise OutboxError(f"{where}: требуется непустая строка")
    return value


def _claim_message(task: Task, owner: str) -> str:
    # Lazy import avoids a cycle: task_dispatch imports this module for dispatch.
    from .task_dispatch import _message  # noqa: PLC0415
    return _message(task, owner)


def make_claim_event(task: Task, owner: str | None = None, message: str | None = None) -> dict:
    owner_text = owner if owner is not None else task.owner
    _text(owner_text, "owner")
    _text(task.claimed_at, "claimed_at")
    message_text = message if message is not None else _claim_message(task, owner_text)
    _text(message_text, "message")
    return {
        "schema": OUTBOX_SCHEMA,
        "kind": EVENT_KIND,
        "event_id": claim_event_id(task.id, owner_text, task.claimed_at),
        "task_id": task.id,
        "owner": owner_text,
        "claimed_at": task.claimed_at,
        "message": message_text,
    }


def _validate_event(record: object, where: str = "event") -> dict:
    if not isinstance(record, dict):
        raise OutboxError(f"{where}: ожидался объект")
    keys = {"schema", "kind", "event_id", "task_id", "owner", "claimed_at", "message"}
    unknown = sorted(set(record) - keys)
    missing = sorted(keys - set(record))
    if unknown or missing:
        raise OutboxError(f"{where}: неизвестные {unknown}, отсутствуют {missing}")
    if record["schema"] != OUTBOX_SCHEMA:
        raise OutboxError(f"{where}: неверная schema")
    if record["kind"] != EVENT_KIND:
        raise OutboxError(f"{where}: kind должен быть {EVENT_KIND}")
    for key in ("event_id", "task_id", "owner", "claimed_at", "message"):
        _text(record[key], f"{where}.{key}")
    expected = claim_event_id(record["task_id"], record["owner"], record["claimed_at"])
    if record["event_id"] != expected:
        raise OutboxError(f"{where}.event_id: не совпадает с детерминированным id")
    return record


def _validate_ack(record: object, where: str = "ack") -> dict:
    if not isinstance(record, dict):
        raise OutboxError(f"{where}: ожидался объект")
    keys = {"schema", "kind", "event_id", "ack_id", "by", "acked_at", "note"}
    unknown = sorted(set(record) - keys)
    missing = sorted(keys - set(record))
    if unknown or missing:
        raise OutboxError(f"{where}: неизвестные {unknown}, отсутствуют {missing}")
    if record["schema"] != OUTBOX_SCHEMA:
        raise OutboxError(f"{where}: неверная schema")
    if record["kind"] != ACK_KIND:
        raise OutboxError(f"{where}: kind должен быть {ACK_KIND}")
    for key in ("event_id", "ack_id", "by", "acked_at", "note"):
        if key == "note":
            if not isinstance(record[key], str):
                raise OutboxError(f"{where}.note: ожидалась строка")
        else:
            _text(record[key], f"{where}.{key}")
    if record["ack_id"] != ack_id_for(record["event_id"]):
        raise OutboxError(f"{where}.ack_id: не совпадает с event_id")
    return record


@dataclass
class OutboxStore:
    path: Path
    events: list[dict] = field(default_factory=list)
    acks: list[dict] = field(default_factory=list)

    def validate(self) -> None:
        seen_events: set[str] = set()
        seen_acks: set[str] = set()
        for index, event in enumerate(self.events):
            _validate_event(event, f"events[{index}]")
            if event["event_id"] in seen_events:
                raise OutboxError(f"events[{index}]: дублируется event_id {event['event_id']}")
            seen_events.add(event["event_id"])
        for index, ack in enumerate(self.acks):
            _validate_ack(ack, f"acks[{index}]")
            if ack["event_id"] not in seen_events:
                raise OutboxError(f"acks[{index}]: ack для неизвестного event_id")
            if ack["event_id"] in seen_acks:
                raise OutboxError(f"acks[{index}]: повторный ack для того же event_id")
            if ack["ack_id"] in seen_acks:
                raise OutboxError(f"acks[{index}]: дублируется ack_id")
            seen_acks.add(ack["event_id"])

    @classmethod
    def load(cls, path: str | Path, *, missing_ok: bool = True) -> "OutboxStore":
        target = Path(path)
        store = cls(path=target)
        if not target.exists():
            if missing_ok:
                return store
            raise OutboxError(f"{target}: outbox не найден")
        try:
            raw = target.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            raise OutboxError(f"{target}: не прочитать ({error})") from error
        seen_events: set[str] = set()
        seen_acks: set[str] = set()
        for lineno, line in enumerate(raw.splitlines(), 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as error:
                raise OutboxError(f"{target}:{lineno}: некорректная JSON ({error})") from error
            if isinstance(record, dict) and record.get("kind") == EVENT_KIND:
                _validate_event(record, f"{target}:{lineno}")
                if record["event_id"] in seen_events:
                    raise OutboxError(f"{target}:{lineno}: дублируется event_id")
                seen_events.add(record["event_id"])
                store.events.append(record)
            elif isinstance(record, dict) and record.get("kind") == ACK_KIND:
                _validate_ack(record, f"{target}:{lineno}")
                if record["event_id"] not in seen_events:
                    raise OutboxError(f"{target}:{lineno}: ack раньше события или для неизвестного event_id")
                if record["event_id"] in seen_acks:
                    raise OutboxError(f"{target}:{lineno}: повторный ack для event_id")
                seen_acks.add(record["event_id"])
                store.acks.append(record)
            else:
                raise OutboxError(f"{target}:{lineno}: неизвестный kind (ожидался {EVENT_KIND}/{ACK_KIND})")
        store.validate()
        return store

    def ack_for(self, event_id: str) -> dict | None:
        return next((ack for ack in self.acks if ack["event_id"] == event_id), None)

    def pending(self) -> list[dict]:
        return [event for event in self.events if self.ack_for(event["event_id"]) is None]

    def event(self, event_id: str) -> dict:
        for event in self.events:
            if event["event_id"] == event_id:
                return dict(event)
        raise OutboxError(f"{event_id}: событие не найдено")

    def deliver(self, event_id: str) -> dict:
        """Idempotent read-only delivery payload; repeated calls are identical.

        No message is sent by this layer; lead keeps using its existing send path.
        """
        return self.event(event_id)

    def _append_line(self, record: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        line = (json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        with self.path.open("ab") as handle:
            handle.write(line)
            handle.flush()
            os.fsync(handle.fileno())

    def append_event(self, record: dict) -> dict:
        _validate_event(record)
        with _board_lock(self.path):
            fresh = OutboxStore.load(self.path)
            existing = next((e for e in fresh.events if e["event_id"] == record["event_id"]), None)
            if existing is not None:
                if existing != record:
                    raise OutboxError(f"{record['event_id']}: событие уже есть с другим содержимым")
                self.events, self.acks = fresh.events, fresh.acks
                return existing
            fresh._append_line(record)
            self.events, self.acks = fresh.events + [record], fresh.acks
            return record

    def append_ack(self, event_id: str, by: str, note: str = "", at: str | None = None) -> dict:
        _text(event_id, "event_id")
        _text(by, "by")
        if not isinstance(note, str):
            raise OutboxError("note: ожидалась строка")
        with _board_lock(self.path):
            fresh = OutboxStore.load(self.path)
            existing = fresh.ack_for(event_id)
            if existing is not None:
                self.events, self.acks = fresh.events, fresh.acks
                return existing
            event = next((e for e in fresh.events if e["event_id"] == event_id), None)
            if event is None:
                raise OutboxError(f"{event_id}: ack для неизвестного события")
            ack = {
                "schema": OUTBOX_SCHEMA,
                "kind": ACK_KIND,
                "event_id": event_id,
                "ack_id": ack_id_for(event_id),
                "by": by,
                "acked_at": at or utc_now(),
                "note": note,
            }
            _validate_ack(ack)
            fresh._append_line(ack)
            self.events, self.acks = fresh.events, fresh.acks + [ack]
            return ack


def recovery_probe(board_path: str | Path, outbox_path: str | Path | None = None) -> dict:
    """Read-only: historical acknowledged events are not current orphans."""
    board = TaskBoard.load(board_path)
    board.validate()
    target = Path(outbox_path) if outbox_path is not None else default_outbox_path(board_path)
    outbox = OutboxStore.load(target)
    by_id = {event["event_id"]: event for event in outbox.events}
    current = _board_fingerprint(board)
    historical = _historical_record_ids(board_path)
    active = [
        task for task in board.tasks
        if task.status in ACTIVE_STATUSES and task.owner and task.claimed_at
    ]
    missing: list[dict] = []
    mismatched: list[str] = []
    expected_ids: set[str] = set()
    for task in active:
        expected = make_claim_event(task, task.owner)
        expected_ids.add(expected["event_id"])
        actual = by_id.get(expected["event_id"])
        if actual is None:
            missing.append(expected)
        elif actual != expected:
            mismatched.append(expected["event_id"])
    unmatched = [
        {"event_id": event["event_id"], "task_id": event["task_id"], "owner": event["owner"]}
        for event in outbox.events if event["event_id"] not in expected_ids
    ]
    # A historical event has a recorded closed task ID, an ack and a later
    # board claim for this task/owner. Do not treat mere task presence or finished
    orphaned, retired = [], []
    for event in unmatched:
        tid, owner = event["task_id"], event["owner"]
        is_retired_identity = hashlib.sha256(tid.encode("utf-8")).hexdigest() in historical
        # History records closed task IDs, not a full verified claim identity.
        # Keep ack as unambiguous completed-delivery evidence; task presence alone
        # is insufficient and unattached events stay orphans.
        if is_retired_identity and outbox.ack_for(event["event_id"]) is not None and any(
                k != event["event_id"] for k in current):
            retired.append(event["event_id"])
        else:
            orphaned.append({"event_id": event["event_id"], "task_id": tid, "owner": owner})
    pending = outbox.pending()
    return {
        "schema": "herness.taskdispatch.recovery.v1",
        "board": str(board_path),
        "outbox": str(target),
        "active_claims": len(active),
        "events": len(outbox.events),
        "acks": len(outbox.acks),
        "missing_events": missing,
        "mismatched_events": mismatched,
        "orphaned_events": orphaned,
        "historical_events": retired,
        "unmatched_events": unmatched,
        "pending_delivery": pending,
        "ok": not missing and not mismatched and not orphaned and not pending,
    }


def repair_missing_events(board_path: str | Path, outbox_path: str | Path | None = None) -> list[dict]:
    """Explicit local repair: append deterministic missing events only; board untouched.

    Read-only until the caller explicitly invokes this (``task_outbox.py repair
    --apply``).  Never sends messages, never launches agents, never edits a
    board field or an existing outbox record.
    """
    target = Path(outbox_path) if outbox_path is not None else default_outbox_path(board_path)
    appended: list[dict] = []
    with _board_lock(Path(board_path)):
        board = TaskBoard.load(board_path)
        board.validate()
        outbox = OutboxStore.load(target)
        active = [
            task for task in board.tasks
            if task.status in ACTIVE_STATUSES and task.owner and task.claimed_at
        ]
        expected = [make_claim_event(task, task.owner) for task in active]
        expected_ids = {event["event_id"] for event in expected}
        current = _board_fingerprint(board)
        historical = _historical_record_ids(board_path)
        unknown = [
            e["event_id"] for e in outbox.events
            if e["event_id"] not in expected_ids and not (
                outbox.ack_for(e["event_id"]) is not None
                and hashlib.sha256(e["task_id"].encode("utf-8")).hexdigest() in historical
                and any(k != e["event_id"] for k in current)
            )
        ]
        # Do not silently touch mismatched/orphaned events; report before
        # appending anything so an inconsistent outbox is not partially edited.
        if unknown:
            raise OutboxError("repair: в outbox есть события вне активных claim (не удаляю): " + ", ".join(unknown))
        for event in expected:
            if event["event_id"] not in {e["event_id"] for e in outbox.events}:
                stored = outbox.append_event(event)
                appended.append(stored)
    return appended
