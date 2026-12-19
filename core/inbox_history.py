"""T-371: Inbox triage resolution -> append-only taskhistory bridge.

A triage decision that references a task (`task_refs`) adds information/change to
that task.  The bridge appends ONE history comment per (decision, task), with
`source_refs` pointing to the raw Inbox envelope and the decision itself.  The
existing T-355 unread/ack gate then makes the next executor account for it.
Idempotency is deterministic: re-running the bridge for the same decision skips
the existing entry (never duplicates, never touches receipts).  No parallel
unread store, no new powers, no network.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .task_history import TaskHistoryError, TaskHistoryStore

SCHEMA = "herness.inbox-history-bridge.v1"
_DECISION_FIELDS = (
    "item_id", "outcome", "why", "goal_refs", "task_refs", "note_refs", "author", "at",
)


class InboxHistoryError(ValueError):
    """Inbox -> history bridge contract violation (fail-closed)."""


def _task_refs(decision: dict) -> list[str]:
    values = decision.get("task_refs", [])
    if not isinstance(values, list):
        raise InboxHistoryError("decision.task_refs: ожидался список")
    out: list[str] = []
    for value in values:
        if not isinstance(value, str) or not value.strip():
            raise InboxHistoryError("decision.task_refs: пустой/нестроковый task id")
        if value not in out:
            out.append(value)
    return out


def decision_ref(decision: dict) -> str:
    """Stable decision reference: digest of the complete append-only decision."""
    normalized = {}
    for key in _DECISION_FIELDS:
        value = decision.get(key)
        if key in ("goal_refs", "task_refs", "note_refs"):
            value = list(value or [])
        normalized[key] = value
    canonical = json.dumps(normalized, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return "gtd:decision:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def raw_ref_for(item: dict) -> str:
    parent = str(item.get("parent_id") or "").strip()
    raw_id = parent or str(item.get("id") or "").strip()
    if not raw_id:
        raise InboxHistoryError("item: нет id/parent_id для source_refs raw")
    return "gtd:raw:" + raw_id


def _entry_text(item: dict, decision: dict) -> str:
    outcome = str(decision.get("outcome") or "").strip()
    why = str(decision.get("why") or "").strip()
    raw_text = str(item.get("raw") or item.get("text") or "").strip()
    if not outcome:
        raise InboxHistoryError("decision.outcome: пусто")
    lines = [f"Inbox triage → {outcome}" + (f": {why}" if why else "")]
    if raw_text:
        lines.append(f"Сообщение: {raw_text}")
    return "\n".join(lines)


def bridge_inbox_decisions(gtd_path: str | Path, history_path: str | Path, *,
                           apply: bool = False) -> dict:
    """Append Inbox triage comments to taskhistory; deterministic/idempotent.

    Preview (`apply=False`) builds the in-memory result without writing.  Only
    `apply=True` saves the append-only history.  Receipts are never created here:
    they belong to the executor's acknowledged_comment_ids path in task_loop.
    """
    gtd_file = Path(gtd_path)
    history_file = Path(history_path)
    try:
        gtd = json.loads(gtd_file.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise InboxHistoryError(f"gtd не читается: {type(error).__name__}: {error}") from error
    if not isinstance(gtd, dict):
        raise InboxHistoryError("gtd: ожидался объект")
    items_raw = gtd.get("items") or []
    decisions_raw = gtd.get("decisions") or []
    if not isinstance(items_raw, list) or not isinstance(decisions_raw, list):
        raise InboxHistoryError("gtd.items/decisions: ожидались списки")
    items: dict[str, dict] = {}
    for raw_item in items_raw:
        if not isinstance(raw_item, dict) or not isinstance(raw_item.get("id"), str):
            raise InboxHistoryError("gtd.items: элемент без строкового id")
        items[raw_item["id"]] = raw_item
    try:
        history = TaskHistoryStore.load(history_file)
    except TaskHistoryError as error:
        raise InboxHistoryError(f"history: {error}") from error

    added = []
    skipped = 0
    no_task_refs = 0
    for index, decision in enumerate(decisions_raw):
        if not isinstance(decision, dict):
            raise InboxHistoryError(f"decisions[{index}]: ожидался объект")
        task_refs = _task_refs(decision)
        if not task_refs:
            no_task_refs += 1
            continue
        item_id = decision.get("item_id")
        item = items.get(item_id) if isinstance(item_id, str) else None
        if item is None:
            raise InboxHistoryError(f"decisions[{index}]: item_id {item_id!r} не найден в gtd.items")
        author = decision.get("author")
        if author not in ("owner", "agent", "worker", "lead"):
            raise InboxHistoryError(f"decisions[{index}]: неизвестный author {author!r}")
        at = decision.get("at")
        if not isinstance(at, str) or not at:
            raise InboxHistoryError(f"decisions[{index}]: отсутствует at")
        try:
            raw_ref = raw_ref_for(item)
        except InboxHistoryError as error:
            raise InboxHistoryError(f"decisions[{index}]: {error}") from error
        dref = decision_ref(decision)
        source_refs = [raw_ref, dref]
        text = _entry_text(item, decision)
        for task_id in task_refs:
            entry_id = "triage-" + hashlib.sha256(
                (task_id + "\x00" + dref).encode("utf-8")).hexdigest()[:16]
            existing = next((e for e in history.entries if e.id == entry_id), None)
            if existing is None:
                existing = next((e for e in history.entries
                                 if e.object_id == task_id and e.kind == "comment"
                                 and dref in e.source_refs), None)
            if existing is not None:
                same = (existing.id == entry_id and existing.object_id == task_id
                        and existing.kind == "comment" and existing.author == author
                        and existing.at == at and existing.text == text
                        and existing.source == "typed"
                        and existing.source_refs == source_refs)
                if not same:
                    raise InboxHistoryError(
                        f"{task_id}: конфликт с существующей записью {existing.id} "
                        f"для решения {dref} (не перезаписываю)")
                skipped += 1
                continue
            try:
                entry = history.append_comment(
                    task_id, author, text, source="typed", at=at,
                    source_refs=source_refs, entry_id=entry_id,
                )
            except TaskHistoryError as error:
                raise InboxHistoryError(f"{task_id}: history отвергла запись: {error}") from error
            added.append(entry)
    if apply and added:
        try:
            history.save(history_file)
        except TaskHistoryError as error:
            raise InboxHistoryError(f"history save: {error}") from error
    return {
        "schema": SCHEMA,
        "gtd": str(gtd_file),
        "history": str(history_file),
        "applied": bool(apply and added),
        "added": [entry.as_dict() for entry in added],
        "added_count": len(added),
        "skipped_count": skipped,
        "skipped_no_task_refs": no_task_refs,
        "revision": history.revision,
    }
