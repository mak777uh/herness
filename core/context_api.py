"""T-366 / D-146 / H-011 / H-012: Unified Context API R0.

Read-only bounded ContextPack by task ID from existing task board, T-355
history/unread receipts, and T-360 knowledge refs.  No claims, writes, sends,
subprocesses, workers or LLM calls happen here.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .task_protocol import ACTIVE_STATUSES, CLOSED_STATUSES, TaskBoard, TaskProtocolError
from .task_history import TaskHistoryError, TaskHistoryStore, utc_now
from .knowledge_refs import (
    KnowledgeCatalog, KnowledgeRefsError, KnowledgeRefsStore, explicit_refs, suggestions,
)


SCHEMA = "herness.context.r0.v1"
DEFAULT_MAX_ITEMS = 32
DEFAULT_MAX_BYTES = 64_000
DEFAULT_MAX_ITEM_CHARS = 1600
MIN_MAX_BYTES = 1024


class ContextApiError(ValueError):
    """Structured context error with an exact repair hint."""

    def __init__(self, code: str, message: str, repair_hint: str = ""):
        super().__init__(message)
        self.code = code
        self.message = message
        self.repair_hint = repair_hint or message

    def as_dict(self) -> dict[str, Any]:
        return {
            "ok": False,
            "error": {
                "code": self.code,
                "message": self.message,
                "repair_hint": self.repair_hint,
            },
        }


@dataclass
class ContextBudget:
    max_items: int = DEFAULT_MAX_ITEMS
    max_bytes: int = DEFAULT_MAX_BYTES
    max_item_chars: int = DEFAULT_MAX_ITEM_CHARS

    def validate(self) -> None:
        if isinstance(self.max_items, bool) or not isinstance(self.max_items, int) \
                or self.max_items < 1:
            raise ContextApiError(
                "invalid_budget", "max_items must be an integer >= 1",
                'use budget={"max_items": 32, "max_bytes": 64000}',
            )
        if isinstance(self.max_bytes, bool) or not isinstance(self.max_bytes, int) \
                or self.max_bytes < MIN_MAX_BYTES:
            raise ContextApiError(
                "invalid_budget", f"max_bytes must be an integer >= {MIN_MAX_BYTES}",
                f"raise max_bytes to at least {MIN_MAX_BYTES}",
            )
        if isinstance(self.max_item_chars, bool) or not isinstance(self.max_item_chars, int) \
                or self.max_item_chars < 40:
            raise ContextApiError(
                "invalid_budget", "max_item_chars must be an integer >= 40",
                "use max_item_chars=1600",
            )

    @classmethod
    def from_value(cls, value: "ContextBudget | dict[str, Any] | None") -> "ContextBudget":
        if value is None:
            result = cls()
        elif isinstance(value, ContextBudget):
            result = value
        elif isinstance(value, dict):
            result = cls(
                max_items=value.get("max_items", DEFAULT_MAX_ITEMS),
                max_bytes=value.get("max_bytes", DEFAULT_MAX_BYTES),
                max_item_chars=value.get("max_item_chars", DEFAULT_MAX_ITEM_CHARS),
            )
        else:
            raise ContextApiError(
                "invalid_budget", "budget must be an object",
                'pass budget={"max_items":32,"max_bytes":64000}',
            )
        result.validate()
        return result

    def as_dict(self) -> dict[str, Any]:
        return {"max_items": self.max_items, "max_bytes": self.max_bytes,
                "max_item_chars": self.max_item_chars}


def _digest(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _file_sha(path: str | Path | None) -> str:
    if path is None:
        return ""
    target = Path(path)
    if not target.exists():
        return ""
    return hashlib.sha256(target.read_bytes()).hexdigest()


def _json_bytes(value: Any) -> int:
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


def _clip(text: Any, limit: int) -> tuple[str, bool]:
    value = "" if text is None else str(text)
    if len(value) <= limit:
        return value, False
    marker = "…[truncated; full ref in links]"
    if limit <= len(marker):
        return value[:limit], True
    return value[:limit - len(marker)] + marker, True


def _entry(entry: Any) -> dict[str, Any]:
    return entry.as_dict() if hasattr(entry, "as_dict") else dict(entry)


def _task_dict(task: Any) -> dict[str, Any]:
    return task.as_dict() if hasattr(task, "as_dict") else dict(task)


def _eligibility(task: Any, board: TaskBoard, reader_id: str) -> dict[str, Any]:
    """Deterministic eligibility reason codes; priority is never eligibility."""
    reasons: list[str] = []
    status = str(getattr(task, "status", ""))
    if status != "open":
        reasons.append(f"status:{status}")
    if getattr(task, "question", None):
        reasons.append("open_question")
    if getattr(task, "ui_impact", "unknown") not in ("yes", "no"):
        reasons.append("ui_decision_required")
    owner = getattr(task, "owner", None)
    if owner and owner != reader_id:
        reasons.append("owned_by_other")
    done_or_archived = {t.id for t in board.tasks if t.status in CLOSED_STATUSES}
    done_or_archived.update(
        t.id for t in getattr(board, "_archive_tasks", []) if t.status in CLOSED_STATUSES
    )
    for blocker in getattr(task, "blocked_by", ()) or ():
        if blocker not in done_or_archived:
            reasons.append(f"blocked_by:{blocker}")
    active_for_reader = any(
        t.status in ACTIVE_STATUSES and getattr(t, "owner", None) == reader_id
        for t in board.tasks
    )
    all_reasons = list(reasons)
    if active_for_reader:
        all_reasons.append("reader_has_active")
    return {
        "eligible_for_claim": not all_reasons,
        "reason_codes": all_reasons,
        "priority": {
            "impact": getattr(task, "impact", None),
            "cost": getattr(task, "cost", None),
            "tie": getattr(task, "tie", None),
            "not_eligibility": True,
        },
        "capacity": {"max_per_agent": 1, "reader_has_active": active_for_reader},
    }


def _legal_moves(task: Any, unread_ids: list[str], eligibility: dict[str, Any],
                 has_knowledge: bool) -> list[dict[str, Any]]:
    """Legal moves with preconditions/reason codes (no hidden dispatch rules)."""
    status = str(getattr(task, "status", ""))
    moves: list[dict[str, Any]] = []
    moves.append({
        "move": "comment",
        "preconditions": {"task_exists": True, "requires_owner_or_agent": True},
        "reason_codes": [],
        "effect": "append history comment (caller performs; context API is read-only)",
    })
    moves.append({
        "move": "link_knowledge",
        "preconditions": {"knowledge_catalog_available": has_knowledge,
                          "explicit_link_only": True},
        "reason_codes": [] if has_knowledge else ["knowledge_unavailable"],
        "effect": "propose/confirm explicit knowledge ref; suggestions are not facts",
    })
    if status == "open":
        moves.append({
            "move": "claim",
            "preconditions": {
                "eligible_for_claim": eligibility["eligible_for_claim"],
                "no_open_question": not bool(getattr(task, "question", None)),
                "ui_decision_known": getattr(task, "ui_impact", "unknown") in ("yes", "no"),
            },
            "reason_codes": eligibility["reason_codes"],
            "effect": "existing TaskBoard.claim gate; priority cannot bypass it",
        })
    elif status == "claimed":
        moves.append({
            "move": "submit_or_finish",
            "preconditions": {"owner_matches_reader": True,
                              "unread_acknowledged": not unread_ids},
            "reason_codes": ["unread_ack_required"] if unread_ids else [],
            "effect": "existing task protocol result path",
        })
    elif status in ("submitted", "review", "running"):
        moves.append({
            "move": "verify_or_continue",
            "preconditions": {"role": "verifier/lead or current owner",
                              "not_self_acceptance": True},
            "reason_codes": [],
            "effect": "existing T-347 verification/execution path",
        })
    if unread_ids:
        moves.append({
            "move": "acknowledge_unread",
            "preconditions": {"required_comment_ids": unread_ids,
                              "receipts_after_ack": True},
            "reason_codes": [],
            "effect": "TaskHistoryStore receipt per reader; no parallel unread system",
        })
    return moves


class ContextApi:
    """Read-only R0 context.get/context.validate over existing authoritative stores."""

    def __init__(self, board_path: str | Path, *,
                 history_path: str | Path | None = None,
                 comments_path: str | Path | None = None,
                 knowledge_path: str | Path | None = None,
                 refs_path: str | Path | None = None):
        self.board_path = Path(board_path)
        self.history_path = (Path(history_path) if history_path
                             else self.board_path.parent / "taskhistory.json")
        self.comments_path = (Path(comments_path) if comments_path
                              else self.board_path.parent / "taskcomments.json")
        self.knowledge_path = (Path(knowledge_path) if knowledge_path
                               else self.board_path.parent / "knowledge.json")
        self.refs_path = (Path(refs_path) if refs_path
                          else self.board_path.parent / "knowledgerefs.json")

    def _board(self) -> TaskBoard:
        try:
            return TaskBoard.load(self.board_path)
        except (OSError, UnicodeError, json.JSONDecodeError, TaskProtocolError) as error:
            raise ContextApiError("board_unreadable", f"board cannot be loaded: {error}",
                                  "check board path/JSON and retry context.get") from error

    def _task(self, board: TaskBoard, task_id: str) -> Any:
        try:
            return board.task(task_id)
        except TaskProtocolError as error:
            raise ContextApiError(
                "task_not_found", str(error),
                f"check task id {task_id!r}; run task_protocol.py list; retry context.get",
            ) from error

    def _history(self) -> TaskHistoryStore | None:
        if not self.history_path.exists():
            return None
        try:
            return TaskHistoryStore.load(self.history_path)
        except (OSError, UnicodeError, TaskHistoryError) as error:
            raise ContextApiError(
                "history_unreadable", f"history cannot be loaded: {error}",
                "validate/fix taskhistory.json; retry context.get",
            ) from error

    def _knowledge(self) -> tuple[KnowledgeCatalog, KnowledgeRefsStore, bool]:
        if not self.knowledge_path.exists():
            return KnowledgeCatalog(), KnowledgeRefsStore(), False
        try:
            catalog = KnowledgeCatalog.load(self.knowledge_path)
            store = KnowledgeRefsStore.load(self.refs_path)
            return catalog, store, True
        except (OSError, UnicodeError, KnowledgeRefsError) as error:
            raise ContextApiError(
                "knowledge_unreadable", f"knowledge cannot be loaded: {error}",
                "validate/fix knowledge.json + knowledgerefs.json; retry context.get",
            ) from error

    def get(self, task_id: str, reader_id: str,
            budget: "ContextBudget | dict[str, Any] | None" = None,
            *, at: str | None = None) -> dict[str, Any]:
        if not str(task_id).strip() or not str(reader_id).strip():
            raise ContextApiError("invalid_request", "task_id and reader_id must be non-empty",
                                  "call context.get(task_id, reader_id, budget)")
        cfg = ContextBudget.from_value(budget)
        board = self._board()
        task = self._task(board, task_id)
        history = self._history()
        catalog, refs_store, knowledge_known = self._knowledge()
        entries = history.entries_for(task_id) if history else []
        unread_entries = history.unread_comments(task_id, reader_id) if history else []
        unread_all = [_entry(e) for e in unread_entries]
        history_all = [_entry(e) for e in entries]
        try:
            explicit = [r.as_dict() for r in explicit_refs(catalog, refs_store, task_id)]
            suggested = [r.as_dict() for r in suggestions(
                catalog, refs_store, task_id,
                " ".join(str(getattr(task, k, "") or "") for k in
                         ("id", "title", "goal", "acceptance", "ui_note", "kind")),
            )]
        except KnowledgeRefsError:
            explicit, suggested = [], []
        task_dict = _task_dict(task)
        eligibility = _eligibility(task, board, reader_id)
        generated_at = at if at is not None else utc_now()
        snapshot_digest = _digest({
            "task": task_dict,
            "board_updated_at": getattr(board, "updated_at", ""),
            "history_revision": getattr(history, "revision", 0),
            "history_ids": [e.get("id") for e in history_all],
            "unread_ids": [e.get("id") for e in unread_all],
            "knowledge_sha": _file_sha(self.knowledge_path),
            "refs_revision": getattr(refs_store, "revision", 0),
        })
        unread_ids_all = [e.get("id") for e in unread_all]
        revisions = {
            "task": _digest(task_dict),
            "board_updated_at": getattr(board, "updated_at", ""),
            "history_revision": getattr(history, "revision", 0) if history else 0,
            "knowledge_sha256": _file_sha(self.knowledge_path),
            "refs_revision": getattr(refs_store, "revision", 0),
            "refs_updated_at": getattr(refs_store, "updated_at", ""),
            "unread_comment_ids": unread_ids_all[:32],
            "unread_comment_ids_truncated": len(unread_ids_all) > 32,
            "unread_comment_ids_total": len(unread_ids_all),
            "unread_comment_ids_digest": _digest(unread_ids_all),
        }
        links = {
            "history": str(self.history_path),
            "comments": str(self.comments_path),
            "knowledge": str(self.knowledge_path),
            "knowledge_refs": str(self.refs_path),
            "task": f"{self.board_path}#{task_id}",
        }
        pack: dict[str, Any] = {
            "schema": SCHEMA,
            "task_id": task_id,
            "reader_id": reader_id,
            "generated_at": generated_at,
            "required": {
                "task": task_dict,
                "goal": getattr(task, "goal", ""),
                "goal_ancestry": [],  # main board has no goal graph; task.goal text is required
                "acceptance": getattr(task, "acceptance", ""),
                "constraints": {
                    "blocked_by": list(getattr(task, "blocked_by", ()) or ()),
                    "ui_impact": getattr(task, "ui_impact", "unknown"),
                    "ui_note": getattr(task, "ui_note", None),
                },
                "eligibility": eligibility,
                "unread_comment_ids": [],
                "unread_count": len(unread_all),
                "knowledge_ref_ids": [r["note_id"] for r in explicit],
                "dependencies": [],
            },
            "unread": [],
            "unread_comment_ids": [],
            "unread_overflow": {"total": len(unread_all), "omitted": 0, "link": links["history"]},
            "history": [],
            "history_total": len(history_all),
            "history_omitted": 0,
            "knowledge_refs": [],
            "knowledge_refs_total": len(explicit),
            "knowledge_refs_omitted": 0,
            "knowledge_suggestions": [],
            "knowledge_suggestions_total": len(suggested),
            "knowledge_suggestions_omitted": 0,
            "links": links,
            "budget": cfg.as_dict(),
            "budget_report": {"used_items": 0, "used_bytes": 0, "truncated": False,
                              "reasons": [], "omitted": {}},
            "freshness": {"snapshot_digest": snapshot_digest, "generated_at": generated_at},
            "state_digest": snapshot_digest,
            "snapshot_digest": snapshot_digest,
            "revisions": revisions,
            "reason_codes": list(eligibility["reason_codes"]),
            "legal_moves": [],
            "required_unread_ack": "acknowledge_unread",
        }
        dependencies = []
        for blocker in getattr(task, "blocked_by", ()) or ():
            try:
                b = board.task(blocker)
                dependencies.append({"id": blocker, "status": b.status})
            except TaskProtocolError:
                dependencies.append({"id": blocker, "status": "missing"})
        pack["required"]["dependencies"] = dependencies
        used_items = 0
        omitted = {"unread": 0, "history": 0, "knowledge_refs": 0, "knowledge_suggestions": 0}
        reasons: list[str] = []

        def current_size() -> int:
            pack["budget_report"]["used_items"] = used_items
            return _json_bytes(pack)

        def item_budget_left() -> bool:
            return used_items < cfg.max_items

        def fits(candidate_pack: dict[str, Any]) -> bool:
            # Reserve the final legal_moves envelope (including current
            # unread ack ids) while deciding each content item.
            trial = dict(candidate_pack)
            trial["legal_moves"] = _legal_moves(
                task, [row["id"] for row in candidate_pack.get("unread", [])],
                eligibility, knowledge_known,
            )
            # Leave a small reserve for final counters/omitted metadata.
            return _json_bytes(trial) <= max(0, cfg.max_bytes - 512)

        # Unread owner comments are always first and highest priority.
        for entry in unread_all:
            if not item_budget_left():
                omitted["unread"] += 1
                continue
            text, truncated = _clip(entry.get("text", ""), cfg.max_item_chars)
            row = {k: entry.get(k) for k in ("id", "kind", "author", "at", "object_id", "source")}
            row.update({"text": text, "text_truncated": truncated,
                        "source_refs": list(entry.get("source_refs") or []),
                        "full_ref": f"{links['history']}#{entry.get('id', '')}"})
            if not fits({**pack, "unread": pack["unread"] + [row]}):
                omitted["unread"] += 1
                continue
            pack["unread"].append(row)
            used_items += 1
        pack["unread_comment_ids"] = [row["id"] for row in pack["unread"]]
        pack["required"]["unread_comment_ids"] = list(pack["unread_comment_ids"])
        pack["unread_overflow"] = {"total": len(unread_all), "omitted": omitted["unread"],
                                   "link": links["history"]}
        if omitted["unread"]:
            reasons.append("unread_budget")
        # Compact relevant history: newest-first, excluding already-shown unread.
        shown_ids = {row["id"] for row in pack["unread"]}
        historical = [e for e in reversed(history_all) if e.get("id") not in shown_ids]
        for index, entry in enumerate(historical):
            if not item_budget_left():
                omitted["history"] += len(historical) - index
                break
            text, truncated = _clip(entry.get("text", ""), cfg.max_item_chars)
            row = {k: entry.get(k) for k in ("id", "kind", "author", "at", "object_id", "source")}
            row.update({"text": text, "text_truncated": truncated,
                        "source_refs": list(entry.get("source_refs") or []),
                        "full_ref": f"{links['history']}#{entry.get('id', '')}"})
            if not fits({**pack, "history": pack["history"] + [row]}):
                omitted["history"] += 1
                continue
            pack["history"].append(row)
            used_items += 1
            if len(pack["history"]) >= 8:
                omitted["history"] += len(historical) - index - 1
                break
        for entry in explicit:
            if not item_budget_left():
                omitted["knowledge_refs"] += 1
                continue
            row = {k: entry.get(k) for k in ("note_id", "title", "summary", "link", "source",
                                             "reason", "object_id", "object_type", "state")}
            if not fits({**pack, "knowledge_refs": pack["knowledge_refs"] + [row]}):
                omitted["knowledge_refs"] += 1
                continue
            pack["knowledge_refs"].append(row)
            used_items += 1
        for entry in suggested:
            if not item_budget_left():
                omitted["knowledge_suggestions"] += 1
                continue
            row = {k: entry.get(k) for k in ("note_id", "title", "summary", "link", "source",
                                             "reason", "object_id", "object_type", "state")}
            if not fits({**pack, "knowledge_suggestions": pack["knowledge_suggestions"] + [row]}):
                omitted["knowledge_suggestions"] += 1
                continue
            pack["knowledge_suggestions"].append(row)
            used_items += 1
        pack["history_omitted"] = omitted["history"]
        pack["knowledge_refs_omitted"] = omitted["knowledge_refs"]
        pack["knowledge_suggestions_omitted"] = omitted["knowledge_suggestions"]
        if any(omitted.values()):
            pack["budget_report"]["truncated"] = True
        pack["budget_report"]["omitted"] = omitted
        pack["budget_report"]["reasons"] = reasons
        pack["legal_moves"] = _legal_moves(task, list(pack["unread_comment_ids"]),
                                           eligibility, knowledge_known)
        # Final hard bound: optional content can be popped last-to-first if
        # envelope counters pushed the serialized pack over the byte budget.
        while _json_bytes(pack) > cfg.max_bytes:
            if pack["knowledge_suggestions"]:
                pack["knowledge_suggestions"].pop()
                omitted["knowledge_suggestions"] += 1
            elif pack["knowledge_refs"]:
                pack["knowledge_refs"].pop()
                omitted["knowledge_refs"] += 1
            elif pack["history"]:
                pack["history"].pop()
                omitted["history"] += 1
            elif pack["unread"]:
                pack["unread"].pop()
                omitted["unread"] += 1
            else:
                for move in pack["legal_moves"]:
                    move["effect"], _ = _clip(move.get("effect", ""), 160)
                if _json_bytes(pack) > cfg.max_bytes:
                    raise ContextApiError(
                        "budget_too_small",
                        f"required envelope and legal_moves exceed max_bytes ({_json_bytes(pack)} > {cfg.max_bytes}; "
                        f"unread={len(pack['unread'])}, history={len(pack['history'])}, "
                        f"refs={len(pack['knowledge_refs'])}, suggestions={len(pack['knowledge_suggestions'])}, "
                        f"legal={_json_bytes(pack['legal_moves'])})",
                        "raise budget.max_bytes or reduce max_item_chars",
                    )
                break
            pack["unread_comment_ids"] = [row["id"] for row in pack["unread"]]
            pack["required"]["unread_comment_ids"] = list(pack["unread_comment_ids"])
            pack["unread_overflow"] = {"total": len(unread_all), "omitted": omitted["unread"],
                                       "link": links["history"]}
            pack["history_omitted"] = omitted["history"]
            pack["knowledge_refs_omitted"] = omitted["knowledge_refs"]
            pack["knowledge_suggestions_omitted"] = omitted["knowledge_suggestions"]
            pack["budget_report"]["omitted"] = dict(omitted)
            pack["budget_report"]["truncated"] = True
            pack["budget_report"]["reasons"] = list(dict.fromkeys(reasons + ["byte_budget"]))
            pack["legal_moves"] = _legal_moves(task, list(pack["unread_comment_ids"]),
                                               eligibility, knowledge_known)
            used_items = (len(pack["unread"]) + len(pack["history"])
                          + len(pack["knowledge_refs"]) + len(pack["knowledge_suggestions"]))
        pack["budget_report"]["used_items"] = used_items
        pack["budget_report"]["truncated"] = bool(
            pack["budget_report"]["truncated"] or any(omitted.values()))
        # used_bytes is part of the serialized pack: iterate to a stable size.
        for _ in range(6):
            measured = _json_bytes(pack)
            if pack["budget_report"]["used_bytes"] == measured:
                break
            pack["budget_report"]["used_bytes"] = measured
        return pack

    def validate(self, pack: dict[str, Any], *, reader_id: str | None = None) -> dict[str, Any]:
        """Freshness check: conservative invalidation on any changed snapshot."""
        task_id = str(pack.get("task_id", ""))
        reader = reader_id or str(pack.get("reader_id", ""))
        if not task_id or not reader:
            raise ContextApiError("invalid_request", "pack needs task_id/reader_id",
                                  "pass a context pack returned by context.get")
        try:
            current = self.get(task_id, reader, ContextBudget(
                max_items=max(1, int(pack.get("budget", {}).get("max_items", DEFAULT_MAX_ITEMS))),
                max_bytes=max(MIN_MAX_BYTES, int(pack.get("budget", {}).get("max_bytes", DEFAULT_MAX_BYTES))),
                max_item_chars=max(40, int(pack.get("budget", {}).get("max_item_chars", DEFAULT_MAX_ITEM_CHARS))),
            ), at=pack.get("generated_at"))
        except ContextApiError as error:
            return {"fresh": False, "reason_codes": ["context_unavailable:" + error.code],
                    "repair_hint": "rebuild with context.get after fixing: " + error.repair_hint}
        old_digest = str(pack.get("snapshot_digest") or pack.get("state_digest") or "")
        if old_digest == current["snapshot_digest"]:
            return {"fresh": True, "reason_codes": [], "repair_hint": ""}
        reasons = []
        old_rev = pack.get("revisions") or {}
        new_rev = current.get("revisions") or {}
        for key in ("task", "board_updated_at", "history_revision", "knowledge_sha256", "refs_revision"):
            if old_rev.get(key) != new_rev.get(key):
                reasons.append("changed:" + key)
        old_unread = list(old_rev.get("unread_comment_ids") or [])
        new_unread = list(new_rev.get("unread_comment_ids") or [])
        if (old_unread != new_unread
                or old_rev.get("unread_comment_ids_digest") != new_rev.get("unread_comment_ids_digest")
                or old_rev.get("unread_comment_ids_total") != new_rev.get("unread_comment_ids_total")):
            reasons.append("changed:unread_comment_ids")
        if not reasons:
            reasons.append("changed:snapshot_digest")
        return {"fresh": False, "reason_codes": reasons,
                "repair_hint": f"stale snapshot for {task_id}: rebuild context.get(task_id={task_id!r}, reader_id={reader!r}) before claim/action"}

    def error_dict(self, error: ContextApiError) -> dict[str, Any]:
        return error.as_dict()


def context_get(task_id: str, reader_id: str,
                budget: "ContextBudget | dict[str, Any] | None" = None,
                *, board_path: str | Path, history_path: str | Path | None = None,
                comments_path: str | Path | None = None,
                knowledge_path: str | Path | None = None,
                refs_path: str | Path | None = None,
                at: str | None = None) -> dict[str, Any]:
    return ContextApi(board_path, history_path=history_path, comments_path=comments_path,
                      knowledge_path=knowledge_path, refs_path=refs_path).get(
        task_id, reader_id, budget, at=at)


def context_validate(pack: dict[str, Any], *, board_path: str | Path,
                     history_path: str | Path | None = None,
                     comments_path: str | Path | None = None,
                     knowledge_path: str | Path | None = None,
                     refs_path: str | Path | None = None,
                     reader_id: str | None = None) -> dict[str, Any]:
    return ContextApi(board_path, history_path=history_path, comments_path=comments_path,
                      knowledge_path=knowledge_path, refs_path=refs_path).validate(
        pack, reader_id=reader_id)
