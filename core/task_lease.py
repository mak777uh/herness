"""T-353 / T-346 slice 3: optional leases, heartbeat, expiry probe, explicit reap.

Leases are opt-in on claim (``TaskBoard.claim(..., lease_ttl=seconds)``): legacy
claims without a lease keep their exact Task shape.  A lease is only renewed by
the current owner and generation before its deadline; expiry is reported by a
read-only probe.  Nothing is ever auto-reaped: an explicit lead/owner command
requeues an expired task with a generation guard and appends an audit record.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from .task_protocol import (
    ACTIVE_STATUSES, Task, TaskBoard, TaskProtocolError, _board_lock,
    _lease_deadline, _utc_seconds, utc_now,
)

LEASE_AUDIT_SCHEMA = "herness.tasklease.audit.v1"
REAP_KIND = "lease.reap"
AUDIT_ACTORS = ("lead", "owner")
AUDIT_KEYS = {
    "schema", "kind", "audit_id", "task_id", "actor", "at", "generation",
    "previous_status", "previous_owner", "previous_claimed_at",
    "previous_lease_owner", "previous_lease_until", "previous_heartbeat_at",
    "reason", "action",
}


class TaskLeaseError(TaskProtocolError):
    """Lease operation violates the opt-in/generation contract."""


def _now_text(now: str | None) -> str:
    return _utc_seconds(now, "now") if now is not None else utc_now()


def _dt(text: str):
    from datetime import datetime, timezone
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def _text(value: object, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise TaskLeaseError(f"{where}: требуется непустая строка")
    return value


def audit_path_for(board_path: str | Path) -> Path:
    board = Path(board_path)
    return board.with_name(board.stem + ".lease-audit.jsonl")


def lease_audit_id(task_id: str, actor: str, at: str, generation: int, reason: str) -> str:
    material = "\n".join(("herness.tasklease.reap.v1", task_id, actor, at, str(generation), reason))
    return "lease-" + hashlib.sha256(material.encode("utf-8")).hexdigest()


def heartbeat(task: Task, owner: str, generation: int, ttl_seconds: int,
              now: str | None = None) -> Task:
    """Renew only the current owner+generation, only before lease expiry."""
    _text(owner, "owner")
    if isinstance(generation, bool) or not isinstance(generation, int):
        raise TaskLeaseError("generation: ожидалось целое")
    if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or ttl_seconds <= 0:
        raise TaskLeaseError("ttl_seconds: целое число секунд > 0")
    now_text = _now_text(now)
    if task.status not in ACTIVE_STATUSES:
        raise TaskLeaseError(f"{task.id}: heartbeat возможен только для активной задачи")
    if task.owner != owner or task.lease_owner != owner:
        raise TaskLeaseError(f"{task.id}: heartbeat разрешён только текущему owner/lease_owner")
    if task.lease_generation != generation:
        raise TaskLeaseError(f"{task.id}: generation {generation} не совпадает с текущим {task.lease_generation}")
    if task.lease_owner is None or task.lease_until is None:
        raise TaskLeaseError(f"{task.id}: у задачи нет активного lease")
    if _dt(now_text) >= _dt(task.lease_until):
        raise TaskLeaseError(f"{task.id}: lease истёк в {task.lease_until}; heartbeat не воскрешает")
    before = (task.heartbeat_at, task.lease_until)
    task.heartbeat_at = now_text
    task.lease_until = _lease_deadline(now_text, ttl_seconds)
    try:
        task.validate()
    except Exception:
        task.heartbeat_at, task.lease_until = before
        raise
    return task


def expiry_probe(board: TaskBoard, now: str | None = None) -> dict:
    """Read-only: list active leased tasks whose lease deadline is reached."""
    board.validate()
    now_text = _now_text(now)
    now_dt = _dt(now_text)
    expired: list[dict] = []
    unleased_active: list[str] = []
    leased_active = 0
    active = 0
    for task in board.tasks:
        if task.status not in ACTIVE_STATUSES:
            continue
        active += 1
        if task.lease_owner is None:
            unleased_active.append(task.id)
            continue
        leased_active += 1
        if task.lease_until is None:
            continue
        until_dt = _dt(task.lease_until)
        if now_dt >= until_dt:
            expired.append({
                "task_id": task.id,
                "owner": task.owner,
                "lease_owner": task.lease_owner,
                "lease_generation": task.lease_generation,
                "lease_until": task.lease_until,
                "heartbeat_at": task.heartbeat_at,
                "overdue_seconds": int((now_dt - until_dt).total_seconds()),
            })
    return {
        "schema": "herness.tasklease.probe.v1",
        "now": now_text,
        "active_claims": active,
        "leased_active": leased_active,
        "unleased_active": unleased_active,
        "expired": expired,
        "ok": not expired,
    }


def reap_task(task: Task, actor: str, expected_generation: int, now: str | None = None,
              reason: str = "lease expired") -> dict:
    """Explicit lead/owner requeue of an expired leased task; returns audit record."""
    if actor not in AUDIT_ACTORS:
        raise TaskLeaseError("actor: reap/requeue разрешён только lead или owner")
    if isinstance(expected_generation, bool) or not isinstance(expected_generation, int):
        raise TaskLeaseError("generation: ожидалось целое")
    _text(reason, "reason")
    now_text = _now_text(now)
    if task.status not in ACTIVE_STATUSES:
        raise TaskLeaseError(f"{task.id}: reap возможен только для активной задачи")
    if task.lease_owner is None or task.lease_until is None or task.lease_generation is None:
        raise TaskLeaseError(f"{task.id}: у задачи нет активного lease")
    if task.lease_generation != expected_generation:
        raise TaskLeaseError(
            f"{task.id}: generation {expected_generation} не совпадает с текущим {task.lease_generation}"
        )
    if _dt(now_text) < _dt(task.lease_until):
        raise TaskLeaseError(f"{task.id}: lease ещё не истёк (до {task.lease_until})")
    before = (
        task.status, task.owner, task.claimed_at, task.lease_owner,
        task.lease_until, task.heartbeat_at, task.lease_generation,
    )
    record = {
        "schema": LEASE_AUDIT_SCHEMA,
        "kind": REAP_KIND,
        "audit_id": lease_audit_id(task.id, actor, now_text, expected_generation, reason),
        "task_id": task.id,
        "actor": actor,
        "at": now_text,
        "generation": expected_generation,
        "previous_status": task.status,
        "previous_owner": task.owner,
        "previous_claimed_at": task.claimed_at,
        "previous_lease_owner": task.lease_owner,
        "previous_lease_until": task.lease_until,
        "previous_heartbeat_at": task.heartbeat_at,
        "reason": reason,
        "action": "requeue_open",
    }
    task.status = "open"
    task.owner = None
    task.claimed_at = None
    task.lease_owner = None
    task.lease_until = None
    task.heartbeat_at = None
    # lease_generation is deliberate history: the next claim increments it, so a
    # stale heartbeat from the old lease can never match a future lease.
    try:
        task.validate()
    except Exception:
        (task.status, task.owner, task.claimed_at, task.lease_owner,
         task.lease_until, task.heartbeat_at, task.lease_generation) = before
        raise
    return record


def load_audit(path: str | Path) -> list[dict]:
    target = Path(path)
    if not target.exists():
        return []
    rows: list[dict] = []
    seen: set[str] = set()
    for lineno, line in enumerate(target.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as error:
            raise TaskLeaseError(f"{target}:{lineno}: некорректная JSON ({error})") from error
        if not isinstance(record, dict) or set(record) != AUDIT_KEYS:
            raise TaskLeaseError(f"{target}:{lineno}: поля audit-записи не совпадают")
        if record["schema"] != LEASE_AUDIT_SCHEMA or record["kind"] != REAP_KIND:
            raise TaskLeaseError(f"{target}:{lineno}: неверная schema/kind")
        for key in ("audit_id", "task_id", "actor", "at", "reason", "action"):
            _text(record[key], f"{target}:{lineno}.{key}")
        if record["actor"] not in AUDIT_ACTORS:
            raise TaskLeaseError(f"{target}:{lineno}: actor не lead/owner")
        if record["audit_id"] in seen:
            raise TaskLeaseError(f"{target}:{lineno}: дублируется audit_id")
        seen.add(record["audit_id"])
        rows.append(record)
    return rows


def append_audit(path: str | Path, record: dict) -> dict:
    if not isinstance(record, dict) or set(record) != AUDIT_KEYS:
        raise TaskLeaseError("audit: набор полей не совпадает")
    if record["schema"] != LEASE_AUDIT_SCHEMA or record["kind"] != REAP_KIND:
        raise TaskLeaseError("audit: неверная schema/kind")
    if record["actor"] not in AUDIT_ACTORS:
        raise TaskLeaseError("audit: actor не lead/owner")
    target = Path(path)
    with _board_lock(target):
        existing = load_audit(target)
        prior = next((row for row in existing if row["audit_id"] == record["audit_id"]), None)
        if prior is not None:
            if prior == record:
                return record
            raise TaskLeaseError(f"audit: {record['audit_id']} уже есть с другим содержимым")
        target.parent.mkdir(parents=True, exist_ok=True)
        line = (json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        with target.open("ab") as handle:
            handle.write(line)
            handle.flush()
            os.fsync(handle.fileno())
    return record


def heartbeat_and_save(board_path: str | Path, task_id: str, owner: str, generation: int,
                       ttl_seconds: int, now: str | None = None) -> Task:
    now_text = _now_text(now)

    def action(board: TaskBoard) -> Task:
        task = heartbeat(board.task(task_id), owner, generation, ttl_seconds, now=now_text)
        board.updated_at = now_text
        return task

    return TaskBoard.mutate(board_path, action)


def reap_expired(board_path: str | Path, task_id: str, actor: str,
                 expected_generation: int, now: str | None = None,
                 reason: str = "lease expired", audit_path: str | Path | None = None) -> dict:
    """Explicit lead/owner reap -> requeue open, generation guard + append-only audit."""
    now_text = _now_text(now)
    target = Path(audit_path) if audit_path is not None else audit_path_for(board_path)
    with _board_lock(Path(board_path)):
        board = TaskBoard.load(board_path)
        board.validate()
        task = board.task(task_id)
        record = reap_task(task, actor, expected_generation, now=now_text, reason=reason)
        board.updated_at = now_text
        # Audit-first: a requeue without its audit record is the forbidden
        # partial state. If the board save fails after the audit append, the
        # audit row records the attempted reap and a retry gets a fresh
        # audit_id; the reverse order silently changed the board.
        append_audit(target, record)
        board.save_locked(board_path)
    return record


# Explicit synonym: reaping an expired lease requeues the task to open.
requeue_expired = reap_expired
