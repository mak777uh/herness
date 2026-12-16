"""D-92/T-130: owner-gated self-spawn сабагента главным агентом (host/UI broker).

Агент НЕ пишет state напрямую. Он (через runtime-tool/команду/маркер — runtime-часть
пока не подключена, см. docs/SELF-SPAWN.md) создаёт заявку в очереди
`data/self-spawn/requests/<id>.json`. Владелец подтверждает её owner-auth'ом; только
после этого host-брокер `approve_spawn` атомарно добавляет сабагента в `state.json`
(с LKG-бэкапом), создаёт default-сессию и пишет аудит. Ошибки/отказы/лимиты не
создают ячейку и не меняют state. Активный UI/root не затрагиваются.
"""
from __future__ import annotations

import json
import os
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .owner_auth import verify_owner_auth

SCHEMA_REQUEST = "herness.self-spawn-request.v1"
MAX_NAME = 64
MAX_SUBAGENTS_PER_PARENT = 8
MAX_SUBAGENTS_TOTAL = 16
MAX_PENDING_PER_PARENT = 4
MAX_REQUESTS = 64
NAME_RE = re.compile(r"[A-Za-zА-Яа-яЁё0-9][A-Za-zА-Яа-яЁё0-9 _.-]{0,63}")
MARKER_RE = re.compile(r"\[\[herness-spawn-subagent:\s*name=(?:\"([^\"\r\n]{1,64})\"|([^\s\]\r\n]{1,64}))\s*\]\]")
ZERO_PAD = 0


class SelfSpawnError(ValueError):
    """Отказ протокола (код — стабильный, без секретов/промпта)."""

    def __init__(self, message: str, code: str = "refused"):
        super().__init__(message)
        self.code = code


def _base(ui_home: str | Path) -> Path:
    return Path(ui_home) / "data" / "self-spawn"


def _state_path(ui_home: str | Path) -> Path:
    return Path(ui_home) / "data" / "state.json"


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _audit(ui_home: str | Path, action: str, request_id: str, parent_id: str, name: str,
           result: str, reason: str = "", **extra: Any) -> None:
    base = _base(ui_home)
    base.mkdir(parents=True, exist_ok=True)
    record: dict[str, Any] = {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "action": action,
        "request_id": request_id,
        "parent_id": parent_id,
        "name": name,
        "result": result,
        "reason": reason,
    }
    record.update(extra)
    with (base / "audit.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def _load_state(ui_home: str | Path) -> tuple[dict, bytes]:
    path = _state_path(ui_home)
    try:
        raw = path.read_bytes()
        state = json.loads(raw.decode("utf-8"))
    except FileNotFoundError as error:
        raise SelfSpawnError("state.json не найден", "no_state") from error
    except (OSError, ValueError, UnicodeDecodeError) as error:
        raise SelfSpawnError("state.json не читается", "state_invalid") from error
    if not isinstance(state, dict) or not isinstance(state.get("cells"), list):
        raise SelfSpawnError("state.json: нет cells", "state_invalid")
    if "sessions" in state and not isinstance(state["sessions"], list):
        raise SelfSpawnError("state.json: sessions не список", "state_invalid")
    if "active_sessions" in state and not isinstance(state["active_sessions"], dict):
        raise SelfSpawnError("state.json: active_sessions не объект", "state_invalid")
    return state, raw


def _parent_cell(state: dict, parent_id: str) -> dict:
    if not isinstance(parent_id, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", parent_id):
        raise SelfSpawnError("неверный parent_id", "invalid_parent")
    for cell in state.get("cells", []):
        if isinstance(cell, dict) and cell.get("id") == parent_id:
            if cell.get("role") in ("lead", "main") or cell.get("id") == "main":
                return cell
            raise SelfSpawnError("сабагента можно создать только у главной ячейки", "invalid_parent")
    raise SelfSpawnError("главная ячейка не найдена", "invalid_parent")


def _clean_name(name: Any) -> str:
    if not isinstance(name, str):
        raise SelfSpawnError("имя должно быть строкой", "invalid_name")
    value = name.strip()
    if not value or len(value) > MAX_NAME or not NAME_RE.fullmatch(value):
        raise SelfSpawnError(
            "имя: 1..64 символов, буквы/цифры/пробел/_.-, без слэшей и переводов строк",
            "invalid_name",
        )
    if value in (".", ".."):
        raise SelfSpawnError("имя зарезервировано", "invalid_name")
    return value


def _subagents(state: dict) -> list[dict]:
    return [c for c in state.get("cells", []) if isinstance(c, dict) and c.get("role") == "subagent"]


def _requests(ui_home: str | Path) -> list[dict]:
    folder = _base(ui_home) / "requests"
    if not folder.is_dir():
        return []
    out: list[dict] = []
    for path in sorted(folder.glob("*.json")):
        try:
            item = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(item, dict) and item.get("id"):
            out.append(item)
    return out


def _pending_for_parent(ui_home: str | Path, parent_id: str,
                        ignore_request: str | None = None) -> list[dict]:
    return [r for r in _requests(ui_home)
            if r.get("status") == "pending" and r.get("parent_id") == parent_id
            and r.get("id") != ignore_request]


def _check_limits(state: dict, ui_home: str | Path, parent_id: str, name: str,
                  ignore_request: str | None = None, *, check_pending: bool = True) -> dict:
    parent = _parent_cell(state, parent_id)
    subs = _subagents(state)
    per_parent = [c for c in subs if c.get("parent") == parent_id]
    if len(per_parent) >= MAX_SUBAGENTS_PER_PARENT:
        raise SelfSpawnError(
            f"лимит сабагентов у {parent_id}: {MAX_SUBAGENTS_PER_PARENT}", "limit_per_parent")
    if len(subs) >= MAX_SUBAGENTS_TOTAL:
        raise SelfSpawnError(f"общий лимит сабагентов: {MAX_SUBAGENTS_TOTAL}", "limit_total")
    folded = name.casefold()
    for cell in per_parent:
        if str(cell.get("name", "")).strip().casefold() == folded:
            raise SelfSpawnError("сабагент с таким именем уже есть", "duplicate_name")
    if check_pending:
        pending = _pending_for_parent(ui_home, parent_id, ignore_request)
        if len(pending) >= MAX_PENDING_PER_PARENT:
            raise SelfSpawnError(
                f"лимит pending-заявок у {parent_id}: {MAX_PENDING_PER_PARENT}", "limit_pending")
        for item in pending:
            if str(item.get("name", "")).strip().casefold() == folded:
                raise SelfSpawnError("заявка с таким именем уже ждёт решения", "duplicate_name")
    return parent


def request_spawn(ui_home: str | Path, parent_id: str, name: str, *,
                  requester: str = "agent-main", trace_id: str | None = None) -> dict:
    """Заявка на сабагента: только очередь, state НЕ меняется."""
    request_id = f"SP-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}-{secrets.token_hex(4)}"
    try:
        clean = _clean_name(name)
        state, _raw = _load_state(ui_home)
        _check_limits(state, ui_home, parent_id, clean)
        if len(_requests(ui_home)) >= MAX_REQUESTS:
            raise SelfSpawnError(f"лимит заявок: {MAX_REQUESTS}", "limit_requests")
        if not isinstance(requester, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,64}", requester):
            raise SelfSpawnError("requester: безопасный идентификатор", "invalid_requester")
        if trace_id is not None and (not isinstance(trace_id, str) or
                                     not re.fullmatch(r"[0-9a-f]{32}", trace_id)):
            raise SelfSpawnError("trace_id: 32 hex", "invalid_trace")
    except SelfSpawnError as error:
        _audit(ui_home, "request", request_id, str(parent_id)[:64], "", "refused", error.code)
        raise
    record = {
        "schema": SCHEMA_REQUEST,
        "id": request_id,
        "parent_id": parent_id,
        "name": clean,
        "requested_by": requester,
        "trace_id": trace_id,
        "at": _now(),
        "status": "pending",
    }
    folder = _base(ui_home) / "requests"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{request_id}.json"
    tmp = target.with_name(f"{target.name}.tmp-{os.getpid()}")
    tmp.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, target)
    _audit(ui_home, "request", request_id, parent_id, clean, "ok", "",
           requester=requester, trace_id=trace_id)
    return record


def _load_request(ui_home: str | Path, request_id: str) -> dict:
    if not isinstance(request_id, str) or not re.fullmatch(r"SP-[A-Za-z0-9-]{1,80}", request_id):
        raise SelfSpawnError("неверный id заявки", "not_found")
    path = _base(ui_home) / "requests" / f"{request_id}.json"
    try:
        item = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise SelfSpawnError("заявка не найдена", "not_found") from error
    if not isinstance(item, dict) or item.get("schema") != SCHEMA_REQUEST:
        raise SelfSpawnError("заявка невалидна", "not_found")
    if item.get("status") != "pending":
        raise SelfSpawnError("заявка уже обработана", "not_pending")
    return item


def _write_request(ui_home: str | Path, request: dict) -> None:
    target = _base(ui_home) / "requests" / f"{request['id']}.json"
    tmp = target.with_name(f"{target.name}.tmp-{os.getpid()}")
    tmp.write_text(json.dumps(request, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, target)


def _save_state(ui_home: str | Path, state: dict, old_raw: bytes) -> None:
    path = _state_path(ui_home)
    lkg = path.with_name("state.json.lkg")
    tmp = path.with_name(f"state.json.tmp-{os.getpid()}")
    data = (json.dumps(state, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    tmp.write_bytes(data)
    try:
        lkg.write_bytes(old_raw)
        os.replace(tmp, path)
    except OSError:
        tmp.unlink(missing_ok=True)
        raise


def _new_subagent_id(state: dict) -> str:
    n = len(_subagents(state)) + 1
    existing = {c.get("id") for c in state.get("cells", []) if isinstance(c, dict)}
    for _ in range(8):
        candidate = f"sub-{n}-{secrets.token_hex(2)}"
        if candidate not in existing:
            return candidate
    raise SelfSpawnError("не удалось выделить id", "write_failed")


def approve_spawn(ui_home: str | Path, request_id: str, passphrase: str) -> dict:
    """Owner-подтверждение: host-брокер создаёт сабагента в state.json."""
    request: dict | None = None
    try:
        request = _load_request(ui_home, request_id)
        if not verify_owner_auth(ui_home, passphrase):
            raise SelfSpawnError("approve: owner-auth неверный или не настроен", "owner_auth")
        state, old_raw = _load_state(ui_home)
        name = _clean_name(request.get("name"))
        parent_id = request.get("parent_id")
        _check_limits(state, ui_home, parent_id, name, ignore_request=request_id,
                      check_pending=False)
        new_id = _new_subagent_id(state)
        now = _now()
        state["cells"].append({
            "id": new_id, "name": name, "role": "subagent",
            "parent": parent_id, "created_at": now,
        })
        sessions = state.setdefault("sessions", [])
        sid = f"{new_id}-default"
        sessions.append({
            "id": sid, "cell_id": new_id, "title": name, "created_at": now,
            "updated_at": now, "file": f"chats/{new_id}.jsonl", "goal": None,
            "archived": False,
        })
        state.setdefault("active_sessions", {})[new_id] = sid
        # active_cell не меняем: self-spawn не должен перехватывать фокус владельца.
        _save_state(ui_home, state, old_raw)
        request["status"] = "approved"
        request["created_id"] = new_id
        request["approved_at"] = now
        _write_request(ui_home, request)
        _audit(ui_home, "approve", request_id, str(parent_id), name, "ok", "", created_id=new_id)
        return {"request": request, "created": {
            "id": new_id, "name": name, "role": "subagent", "parent": parent_id,
            "created_at": now, "session_id": sid,
        }}
    except SelfSpawnError as error:
        rid = request_id if isinstance(request_id, str) else ""
        parent = str(request.get("parent_id", "")) if request else ""
        name = str(request.get("name", "")) if request else ""
        _audit(ui_home, "approve", rid, parent, name, "refused", error.code)
        raise
    except OSError as error:
        _audit(ui_home, "approve", str(request_id), "", "", "error", "write_failed")
        raise SelfSpawnError(f"approve: ошибка записи state: {type(error).__name__}", "write_failed") from error


def deny_spawn(ui_home: str | Path, request_id: str, passphrase: str,
               reason: str = "owner_denied") -> dict:
    """Owner отклоняет заявку; state не меняется."""
    request: dict | None = None
    try:
        request = _load_request(ui_home, request_id)
        if not verify_owner_auth(ui_home, passphrase):
            raise SelfSpawnError("deny: owner-auth неверный или не настроен", "owner_auth")
        safe_reason = "owner_denied" if reason not in ("owner_denied", "limit", "unsafe_name", "other") else reason
        request["status"] = "denied"
        request["denied_at"] = _now()
        request["reason"] = safe_reason
        _write_request(ui_home, request)
        _audit(ui_home, "deny", request_id, str(request.get("parent_id", "")),
               str(request.get("name", "")), "ok", safe_reason)
        return request
    except SelfSpawnError as error:
        _audit(ui_home, "deny", str(request_id), "", "", "refused", error.code)
        raise


def list_requests(ui_home: str | Path, status: str | None = None) -> list[dict]:
    items = []
    for request in _requests(ui_home):
        if status and request.get("status") != status:
            continue
        items.append({k: request.get(k) for k in (
            "id", "parent_id", "name", "requested_by", "trace_id", "at", "status",
            "created_id", "approved_at", "denied_at", "reason") if request.get(k) is not None})
    return items


def request_from_markers(ui_home: str | Path, parent_id: str, text: str, *,
                         requester: str = "agent-main", trace_id: str | None = None,
                         limit: int = 2) -> dict:
    """Хост/UI-хук: выделить из ответа главного маркеры
    `[[herness-spawn-subagent: name="Имя"]]` и создать ТОЛЬКО pending-заявки.
    Сам агент state не пишет; маркер — лишь запрос, owner-approve отдельно.
    Возвращает {"markers": n, "requests": [...], "refused": [codes]}.
    """
    if not isinstance(text, str):
        return {"markers": 0, "requests": [], "refused": ["invalid_text"]}
    markers = MARKER_RE.findall(text)[:max(0, min(int(limit), 2))]
    requests: list[dict] = []
    refused: list[str] = []
    for quoted, bare in markers:
        name = quoted or bare
        try:
            requests.append(request_spawn(ui_home, parent_id, name, requester=requester,
                                          trace_id=trace_id))
        except SelfSpawnError as error:
            refused.append(error.code)
    return {"markers": len(markers), "requests": requests, "refused": refused}
