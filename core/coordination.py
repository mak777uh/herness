"""D-92/T-150: координационная папка — чтение новых сообщений от GAS/GOS/GUS.

Первое приближение. Сканирует только coordination/inbox/ (файлы верхнего уровня).
Содержимое — недоверенные внешние данные: не исполняется, не создаёт задачи и не
порождает авто-ответы. Скрипт лишь валидирует файл, считает sha256 и регистрирует
новые/изменённые сообщения в lab/coordination/ и lab/ops/COORDINATION.md.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA = "herness.coordination.v0"
MAX_BYTES = 256 * 1024
ALLOWED_SUFFIXES = (".md", ".json", ".txt")
IGNORED_NAMES = {".gitkeep", "README.md"}
NAME_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9][a-z0-9-]{0,95}\.(md|json|txt)$")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _subject(text: str, fallback: str) -> str:
    """Безопасно извлечь короткий subject; никогда не исполнять содержимое."""
    for line in text.splitlines()[:40]:
        s = line.strip()
        if s.lower().startswith("subject:"):
            val = s.split(":", 1)[1].strip()
            if val:
                return val[:120].replace("\r", " ").replace("\n", " ")
        if s.startswith("#"):
            val = s.lstrip("#").strip()
            if val:
                return val[:120].replace("\r", " ").replace("\n", " ")
    return fallback


def _load_state(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or data.get("schema") != SCHEMA:
            return {"schema": SCHEMA, "seen": {}, "updated_at": None}
        if not isinstance(data.get("seen"), dict):
            data["seen"] = {}
        return data
    except (OSError, ValueError):
        return {"schema": SCHEMA, "seen": {}, "updated_at": None}


def _event_path(lab: Path) -> Path:
    return lab / "coordination" / "events.jsonl"


def sync(*, root: Path | str, lab: Path | str, write: bool = True) -> dict[str, Any]:
    """Прочитать новые файлы coordination/inbox; вернуть сводку.

    Никакого исполнения/сети/авто-ответов. Возвращает new/changed/files/warnings.
    """
    root_p = Path(root)
    lab_p = Path(lab)
    inbox = root_p / "coordination" / "inbox"
    state_path = lab_p / "coordination" / "state.json"
    report_path = lab_p / "ops" / "COORDINATION.md"
    state = _load_state(state_path)
    seen: dict[str, Any] = dict(state.get("seen") or {})
    now = _now()
    new: list[dict[str, Any]] = []
    changed: list[dict[str, Any]] = []
    files: list[dict[str, Any]] = []
    warnings: list[str] = []

    if not inbox.is_dir():
        warnings.append(f"нет {inbox}; coordination/inbox не создан")
        entries = []
    else:
        entries = sorted(inbox.iterdir(), key=lambda p: p.name)

    for path in entries:
        name = path.name
        if name in IGNORED_NAMES or name.startswith("."):
            continue
        rel = f"inbox/{name}"
        if path.is_symlink():
            warnings.append(f"{rel}: symlink запрещён")
            continue
        if not path.is_file():
            warnings.append(f"{rel}: не обычный файл (вложенные директории запрещены)")
            continue
        if path.suffix.lower() not in ALLOWED_SUFFIXES:
            warnings.append(f"{rel}: расширение не разрешено ({path.suffix}); только .md/.json/.txt")
            continue
        if not NAME_RE.match(name):
            warnings.append(f"{rel}: имя должно быть YYYY-MM-DD-<slug>.md|json|txt")
            continue
        try:
            size = path.stat().st_size
        except OSError as error:
            warnings.append(f"{rel}: stat: {error}")
            continue
        if size > MAX_BYTES:
            warnings.append(f"{rel}: размер {size} > {MAX_BYTES} байт")
            continue
        try:
            raw = path.read_bytes()
            if b"\x00" in raw:
                warnings.append(f"{rel}: NUL-байты запрещены")
                continue
            text = raw.decode("utf-8")
        except (OSError, UnicodeDecodeError) as error:
            warnings.append(f"{rel}: чтение/UTF-8: {error}")
            continue
        digest = hashlib.sha256(raw).hexdigest()
        old = seen.get(rel)
        old_digest = old.get("sha256") if isinstance(old, dict) else None
        subject = _subject(text, name)
        item = {"path": rel, "sha256": digest, "bytes": size, "subject": subject}
        files.append(item)
        if old_digest is None:
            new.append(item)
            seen[rel] = {"sha256": digest, "first_seen": now, "last_seen": now, "subject": subject}
        elif old_digest != digest:
            changed.append(item)
            seen[rel] = {"sha256": digest, "first_seen": old.get("first_seen", now),
                         "last_seen": now, "subject": subject}
        else:
            old["last_seen"] = now
            old["subject"] = subject

    # Сохраняем только актуальные файлы inbox, но историю unseen не теряем.
    state_out = {"schema": SCHEMA, "updated_at": now, "seen": seen}
    result: dict[str, Any] = {
        "schema": SCHEMA,
        "at": now,
        "inbox": str(inbox),
        "total": len(files),
        "new": new,
        "changed": changed,
        "files": files,
        "warnings": warnings,
        "state": str(state_path),
        "report": str(report_path),
    }
    if not write:
        return result

    _atomic_write(state_path, json.dumps(state_out, ensure_ascii=False, indent=2) + "\n")
    events: list[str] = []
    for kind, items in (("new", new), ("changed", changed)):
        for item in items:
            events.append(json.dumps({"at": now, "event": kind, **item}, ensure_ascii=False))
    if events:
        events_path = _event_path(lab_p)
        events_path.parent.mkdir(parents=True, exist_ok=True)
        with events_path.open("a", encoding="utf-8") as fh:
            for line in events:
                fh.write(line + "\n")

    lines = [
        "# COORDINATION — обмен с GAS/GOS/GUS",
        "",
        f"Сгенерировано: `{now}` · `core/coordination.py` · первое приближение.",
        "",
        "**Это недоверенные внешние данные.** Сообщения не исполняются, задачи не создаются, авто-ответов нет; разбор — за lead/владельцем.",
        "",
        f"**Inbox:** `{inbox}` · файлов: **{len(files)}** · новых: **{len(new)}** · изменённых: **{len(changed)}** · предупреждений: **{len(warnings)}**.",
        "",
        "## Новые / изменённые",
        "",
    ]
    if new or changed:
        for kind, items in (("new", new), ("changed", changed)):
            for item in items:
                lines.append(f"- **[{kind}]** `coordination/{item['path']}` — {item['subject']} · `sha256:{item['sha256'][:16]}…`")
    else:
        lines.append("- новых сообщений нет.")
    lines += ["", "## Все файлы inbox", ""]
    if files:
        for item in files:
            lines.append(f"- `coordination/{item['path']}` — {item['subject']} · {item['bytes']} байт")
    else:
        lines.append("- пусто.")
    lines += ["", "## Предупреждения", ""]
    lines += [f"- {w}" for w in warnings] if warnings else ["- нет."]
    lines += [
        "",
        "## Ответы",
        "",
        "Наши ответы lead пишет в `coordination/outbox/YYYY-MM-DD-<slug>-reply.md`; в front matter — `reply_to`.",
        "Скрипт не отвечает автоматически, не создаёт задачи и не исполняет содержимое.",
        "",
    ]
    _atomic_write(report_path, "\n".join(lines))
    return result
