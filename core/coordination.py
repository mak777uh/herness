"""D-92/T-150 + T-415: coordination inbox sync — fail-closed, CAS, idempotent events.

Scans coordination/inbox/ only; content is untrusted data, never executed,
never creates tasks or auto-replies.  T-415 hardening:
- corrupt/invalid state raises CONFLICT and is quarantined (never treated as empty);
- single-writer lock + compare-and-swap on state before commit;
- event IDs are deterministic and events are appended idempotently;
- seen state is committed only after events + report are durable;
- Markdown report escapes untrusted subjects.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

SCHEMA = "herness.coordination.v0"
MAX_BYTES = 256 * 1024
ALLOWED_SUFFIXES = (".md", ".json", ".txt")
IGNORED_NAMES = {".gitkeep", "README.md"}
NAME_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9][a-z0-9-]{0,95}\.(md|json|txt)$")


class CoordinationError(ValueError):
    def __init__(self, code: str, message: str, **extra: Any):
        super().__init__(message)
        self.code = code
        self.message = message
        self.extra = extra


class CoordinationConflict(CoordinationError):
    def __init__(self, message: str, **extra: Any):
        super().__init__("CONFLICT", message, **extra)


class CoordinationLocked(CoordinationError):
    def __init__(self, message: str, **extra: Any):
        super().__init__("LOCKED", message, **extra)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _compact_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _atomic_write(path: Path, text: str, *, expected: bytes | None | object = ...,
                  ) -> None:
    """Unique temp + fsync + optional compare-and-swap before replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = text.encode("utf-8")
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        if expected is not ...:
            current = path.read_bytes() if path.exists() else None
            if current != expected:
                raise CoordinationConflict(f"CAS failed: {path} changed during sync")
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def _md_escape(text: str) -> str:
    """Escape untrusted text for inline Markdown (no raw links/HTML/emphasis)."""
    value = str(text).replace("\r", " ").replace("\n", " ")
    out = []
    for ch in value:
        if ch in "\\`*_[]()<>#|~!":
            out.append("\\" + ch)
        else:
            out.append(ch)
    return "".join(out)


def _subject(text: str, fallback: str) -> str:
    """Extract a short subject; never interpret content."""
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


def _state_path(lab: Path) -> Path:
    return lab / "coordination" / "state.json"


def _event_path(lab: Path) -> Path:
    return lab / "coordination" / "events.jsonl"


@contextlib.contextmanager
def _sync_lock(lock_path: Path) -> Iterator[None]:
    """Single-writer interprocess lock; release only our own token."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    token = f"{os.getpid()}:{_now()}:{os.urandom(8).hex()}"
    flags = os.O_CREAT | os.O_EXCL | os.O_RDWR | getattr(os, "O_BINARY", 0)
    try:
        fd = os.open(lock_path, flags, 0o644)
    except FileExistsError as error:
        raise CoordinationLocked(
            f"another coordination sync holds {lock_path}; retry after it finishes",
            lock=str(lock_path),
        ) from error
    try:
        os.write(fd, token.encode("utf-8"))
    finally:
        os.close(fd)
    try:
        yield
    finally:
        try:
            if lock_path.exists() and lock_path.read_text(encoding="utf-8") == token:
                lock_path.unlink()
        except OSError:
            pass


def _quarantine(state_path: Path, raw: bytes | None) -> str | None:
    if raw is None:
        return None
    digest = hashlib.sha256(raw).hexdigest()[:12]
    target = state_path.with_name(f"{state_path.name}.quarantine.{_compact_now()}.{digest}")
    suffix = 1
    while target.exists():
        target = state_path.with_name(
            f"{state_path.name}.quarantine.{_compact_now()}.{digest}.{suffix}")
        suffix += 1
    _atomic_write(target, raw.decode("utf-8", errors="replace"))
    return str(target)


def _load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"schema": SCHEMA, "seen": {}, "updated_at": None, "revision": 0}
    try:
        raw = path.read_bytes()
        data = json.loads(raw.decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise CoordinationConflict(f"corrupt coordination state: {error}", state=str(path)) from error
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise CoordinationConflict("invalid coordination state schema", state=str(path))
    seen = data.get("seen")
    if not isinstance(seen, dict):
        raise CoordinationConflict("invalid coordination state: seen is not an object", state=str(path))
    for key, value in seen.items():
        if not isinstance(key, str) or not isinstance(value, dict):
            raise CoordinationConflict("invalid coordination state seen entry", state=str(path))
        if not isinstance(value.get("sha256"), str) or not value["sha256"]:
            raise CoordinationConflict(f"invalid seen sha256 for {key}", state=str(path))
    revision = data.get("revision", 0)
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 0:
        raise CoordinationConflict("invalid coordination state revision", state=str(path))
    data["revision"] = revision
    return data


def _event_id(kind: str, path: str, sha256: str) -> str:
    material = f"herness.coordination.event.v1\n{kind}\n{path}\n{sha256}"
    return "ce-" + hashlib.sha256(material.encode("utf-8")).hexdigest()[:24]


def _append_events(path: Path, records: list[dict[str, Any]]) -> list[str]:
    """Idempotent append: existing event IDs are never duplicated/replaced."""
    path.parent.mkdir(parents=True, exist_ok=True)
    existing_lines: list[str] = []
    existing: dict[str, str] = {}
    if path.exists():
        try:
            existing_lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError) as error:
            raise CoordinationConflict(f"coordination events unreadable: {error}",
                                       events=str(path)) from error
        for line in existing_lines:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except ValueError as error:
                raise CoordinationConflict(f"corrupt coordination event line: {error}",
                                           events=str(path)) from error
            if not isinstance(row, dict) or not isinstance(row.get("event_id"), str):
                raise CoordinationConflict("coordination event without event_id", events=str(path))
            payload = json.dumps(row, ensure_ascii=False, sort_keys=True)
            if row["event_id"] in existing and existing[row["event_id"]] != payload:
                raise CoordinationConflict("conflicting coordination event id", events=str(path))
            existing[row["event_id"]] = payload
    output = list(existing_lines)
    new_ids: list[str] = []
    changed = False
    for record in records:
        eid = record["event_id"]
        payload = json.dumps(record, ensure_ascii=False, sort_keys=True)
        if eid in existing:
            if existing[eid] != payload:
                raise CoordinationConflict("conflicting coordination event id", events=str(path))
            continue
        output.append(json.dumps(record, ensure_ascii=False))
        existing[eid] = payload
        new_ids.append(eid)
        changed = True
    if changed:
        _atomic_write(path, "\n".join(output) + "\n")
    return new_ids


def sync(*, root: Path | str, lab: Path | str, write: bool = True) -> dict[str, Any]:
    """Синхронизировать coordination/inbox → events/report/state.

    No execution, network or auto-replies.  Corruption raises CONFLICT (with a
    quarantine copy when write=True); concurrent sync raises LOCKED.
    """
    root_p = Path(root)
    lab_p = Path(lab)
    inbox = root_p / "coordination" / "inbox"
    state_path = _state_path(lab_p)
    report_path = lab_p / "ops" / "COORDINATION.md"
    lock_path = state_path.with_suffix(state_path.suffix + ".lock")

    cm = _sync_lock(lock_path) if write else contextlib.nullcontext()
    with cm:
        original_bytes = state_path.read_bytes() if state_path.exists() else None
        try:
            state = _load_state(state_path)
        except CoordinationConflict as conflict:
            if write and original_bytes is not None:
                quarantine = _quarantine(state_path, original_bytes)
                raise CoordinationConflict(str(conflict), state=str(state_path),
                                           quarantine=quarantine) from conflict
            raise
        seen: dict[str, Any] = {k: dict(v) for k, v in (state.get("seen") or {}).items()}
        now = _now()
        new: list[dict[str, Any]] = []
        changed: list[dict[str, Any]] = []
        files: list[dict[str, Any]] = []
        warnings: list[str] = []

        if not inbox.is_dir():
            warnings.append(f"нет {inbox}; coordination/inbox не создан")
            entries: list[Path] = []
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
                seen[rel] = {"sha256": digest, "first_seen": old.get("first_seen", now),
                             "last_seen": now, "subject": subject}

        result: dict[str, Any] = {
            "schema": SCHEMA,
            "status": "ok",
            "at": now,
            "inbox": str(inbox),
            "total": len(files),
            "new": new,
            "changed": changed,
            "files": files,
            "warnings": warnings,
            "state": str(state_path),
            "report": str(report_path),
            "revision": int(state.get("revision", 0)),
            "event_ids": [],
        }
        if not write:
            return result

        # Build idempotent event records first (deterministic event_id).
        event_records: list[dict[str, Any]] = []
        for kind, items in (("new", new), ("changed", changed)):
            for item in items:
                event_records.append({
                    "event_id": _event_id(kind, item["path"], item["sha256"]),
                    "at": now, "event": kind, **item,
                })
        # Commit order: events -> report -> CAS -> state.  A crash/failure before
        # state leaves the message unseen; retry reuses the same event IDs.
        if event_records:
            new_ids = _append_events(_event_path(lab_p), event_records)
            result["event_ids"] = new_ids
        else:
            # still surface existing IDs for idempotent repeated sync? Keep [].
            result["event_ids"] = []

        lines = [
            "# COORDINATION — обмен с GAS/GOS/GUS",
            "",
            f"Сгенерировано: `{now}` · `core/coordination.py` · T-415 fail-closed/CAS.",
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
                    lines.append(
                        f"- **[{kind}]** `coordination/{_md_escape(item['path'])}` — "
                        f"{_md_escape(item['subject'])} · `sha256:{item['sha256'][:16]}…`"
                    )
        else:
            lines.append("- новых сообщений нет.")
        lines += ["", "## Все файлы inbox", ""]
        if files:
            for item in files:
                lines.append(
                    f"- `coordination/{_md_escape(item['path'])}` — "
                    f"{_md_escape(item['subject'])} · {item['bytes']} байт"
                )
        else:
            lines.append("- пусто.")
        lines += ["", "## Предупреждения", ""]
        lines += [f"- {_md_escape(w)}" for w in warnings] if warnings else ["- нет."]
        lines += [
            "",
            "## Ответы",
            "",
            "Наши ответы lead пишет в `coordination/outbox/YYYY-MM-DD-<slug>-reply.md`; в front matter — `reply_to`.",
            "Скрипт не отвечает автоматически, не создаёт задачи и не исполняет содержимое.",
            "",
        ]
        _atomic_write(report_path, "\n".join(lines))

        state_out = {"schema": SCHEMA, "updated_at": now, "seen": seen,
                     "revision": int(state.get("revision", 0)) + 1}
        # CAS: state must still equal what we loaded before committing seen.
        _atomic_write(state_path, json.dumps(state_out, ensure_ascii=False, indent=2) + "\n",
                      expected=original_bytes)
        result["revision"] = state_out["revision"]
        return result
