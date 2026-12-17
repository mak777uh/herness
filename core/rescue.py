"""D-83/task-59 — безопасный read-only срез rescue.

Это НЕ полный recovery: здесь диагностика/чтение состояния, отказ от
разрушительных действий и safe-mode (флаг для UI). Owner-аутентификация,
rollback, watchdog и rescue-агент остаются задачей task-59. Read-only команды
не меняют root, историю, intake или ключи; вывод редактирует секреты.
"""

from __future__ import annotations

import json
import os
import re
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .owner_auth import verify_owner_auth

RESCUE_SCHEMA = "herness.rescue.v1"
CHECK_SCHEMA = "herness.rescue-check.v1"
READ_ONLY_COMMANDS = ("status", "check", "logs", "last-error", "export-diagnostics", "list-lkg")
SAFE_MODE_COMMAND = "safe-mode"
OWNER_AUTH_COMMAND = "owner-auth"
RESTORE_UI_COMMAND = "restore-ui-state"
RESTORE_IMAGE_COMMAND = "restore-image"
DISABLE_EXTENSION_COMMAND = "disable-extension"
DESTRUCTIVE_COMMANDS = ("rollback", "restore-lkg")
LOG_FILES = (
    "runs/accept/accept-debug.log",
    "runs/accept/warm.log",
    "runs/accept/warm-error.txt",
    "runs/accept/stream.jsonl",
)
MAX_TAIL = 200
MAX_READ_BYTES = 256 * 1024
_SECRET_PATTERNS = (
    (re.compile(r"sk-[A-Za-z0-9_-]{8,}"), "[REDACTED]"),
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)((?:api[_-]?key|token|secret|password)\s*[=:]\s*)[^\s,;\"']+"), r"\1[REDACTED]"),
)


class RescueError(ValueError):
    def __init__(self, message: str, exit_code: int = 2):
        super().__init__(message)
        self.exit_code = exit_code


def redact(text: str) -> str:
    result = text
    for pattern, replacement in _SECRET_PATTERNS:
        result = pattern.sub(replacement, result)
    return result


def _tail(path: Path, lines: int) -> str:
    if not path.exists() or not path.is_file():
        return ""
    data = path.read_bytes()
    if len(data) > MAX_READ_BYTES:
        data = data[-MAX_READ_BYTES:]
    text = data.decode("utf-8", errors="replace")
    return "\n".join(text.splitlines()[-lines:])


def _file_info(root: Path, relative: str) -> dict:
    path = root / relative
    if not path.exists():
        return {"path": relative, "exists": False}
    stat = path.stat()
    return {
        "path": relative, "exists": True, "size": stat.st_size,
        "mtime": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(timespec="seconds"),
    }


def _pending_intake(root: Path) -> list[str]:
    intake = root / "intake"
    if not intake.is_dir():
        return []
    return sorted(path.name for path in intake.glob("T-*.json") if path.is_file())


def _last_stream_event(root: Path) -> dict | None:
    path = root / "runs" / "accept" / "stream.jsonl"
    if not path.exists():
        return None
    for line in reversed(_tail(path, 20).splitlines()):
        if not line.strip():
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            return {"type": "invalid-json"}
        # Никаких answer/raw/секретов: только структурные поля события.
        return {key: data[key] for key in ("type", "verdict", "seconds", "t_ms") if key in data}
    return None


def _lkg(root: Path) -> list[dict]:
    found: list[dict] = []
    image_lkg = root / "core-rs" / "acc.img.lkg"
    if image_lkg.is_file():
        found.append({"path": "core-rs/acc.img.lkg", "kind": "file", "name": "acc.img.lkg",
                      "size": image_lkg.stat().st_size})
    for name in ("lkg", "LKG", "backups", ".herness-lkg"):
        base = root / name
        if not base.is_dir():
            continue
        for path in sorted(base.iterdir()):
            if path.is_dir():
                found.append({"path": f"{name}/{path.name}", "kind": "dir", "name": path.name})
            elif path.is_file():
                found.append({"path": f"{name}/{path.name}", "kind": "file", "name": path.name,
                              "size": path.stat().st_size})
    return found


def _ui_state_info(ui_home: str | Path | None) -> dict | None:
    """Метаданные UI state/LKG без чтения содержимого (никаких секретов/чатов)."""
    if ui_home is None:
        return None
    base = Path(ui_home)
    data = base / "data" if (base / "data").is_dir() else base
    state = _file_info(data, "state.json")
    lkg = _file_info(data, "state.json.lkg")
    return {"home": str(base), "data": str(data), "state": state, "lkg": lkg,
            "lkg_available": bool(lkg.get("exists"))}


def rescue_status(root: str | Path, ui_home: str | Path | None = None) -> dict:
    """Read-only снимок; не запускает комнату/агента и не пишет в root."""
    base = Path(root)
    return {
        "schema": RESCUE_SCHEMA,
        "mode": "read-only-diagnostics",
        "root": str(base),
        "root_exists": base.exists(),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "image": _file_info(base, "core-rs/acc.img"),
        "image_lkg": _file_info(base, "core-rs/acc.img.lkg"),
        "kernel": _file_info(base, "core-rs/boot/vmlinuz-own-hardened2"),
        "room_manifest": _file_info(base, "lab/room.json"),
        "pending_intake": _pending_intake(base),
        "stream_last": _last_stream_event(base),
        "lock_present": (base / "lock").exists(),
        "history": _file_info(base, "intake/history.jsonl"),
        "lkg": _lkg(base),
        "ui_state": _ui_state_info(ui_home),
        "read_only": True,
        "limits": [
            "rescue read-only срез: diagnostics/check; не запускает/останавливает UI, комнату или QEMU",
            "generic rollback/restore-lkg намеренно отказывают; канонические восстановления — restore-ui-state/restore-image/disable-extension/break-glass",
            "safe-mode — флаг UI; watchdog host-level; реальный launcher/сервис не установлен",
        ],
    }


def rescue_logs(root: str | Path, tail: int = 40, file_name: str | None = None) -> list[dict]:
    if tail < 1 or tail > MAX_TAIL:
        raise RescueError(f"tail: 1..{MAX_TAIL}")
    base = Path(root)
    names = [file_name] if file_name else list(LOG_FILES)
    if file_name and file_name not in LOG_FILES:
        raise RescueError(f"неизвестный rescue-лог: {file_name}")
    result = []
    for name in names:
        path = base / name
        result.append({
            "file": name,
            "exists": path.exists(),
            "lines": [redact(line) for line in _tail(path, tail).splitlines()],
        })
    return result


def rescue_check(root: str | Path, ui_home: str | Path | None = None) -> dict:
    """T-273: bounded read-only recovery readiness check.

    This is a host-level diagnostic composition (no model/provider/network,
    no subprocess, no shell, no writes). It reuses the deterministic rescue
    agent's read-only diagnosis and reports a small explicit verdict with
    blockers/warnings and owner-gated suggestions. It never executes a
    repair and does not change owner-gated commands.
    """
    from .rescue_agent import diagnose  # lazy: rescue_agent imports this module

    diagnosed = diagnose(root, ui_home=ui_home)
    checks: list[dict] = []

    def add(check_id: str, ok: bool, severity: str, detail: str) -> None:
        checks.append({"id": check_id, "ok": bool(ok), "severity": severity, "detail": detail})

    add("root_exists", bool(diagnosed.get("root_exists")), "blocked",
        "корень herness существует" if diagnosed.get("root_exists") else "корень herness не найден")
    image = diagnosed.get("image") or {}
    image_lkg = diagnosed.get("image_lkg") or {}
    add("image_exists", bool(image.get("exists")), "blocked",
        "core-rs/acc.img найден" if image.get("exists") else "core-rs/acc.img отсутствует")
    add("image_lkg_exists", bool(image_lkg.get("exists")), "warning",
        "core-rs/acc.img.lkg найден" if image_lkg.get("exists") else "LKG-образ отсутствует")
    pending = diagnosed.get("pending_intake") or []
    add("pending_intake_clear", not pending, "warning",
        "pending intake нет" if not pending else f"pending intake: {len(pending)} (не трогать активную очередь)")
    lock_present = bool(diagnosed.get("lock_present"))
    add("lock_clear", not lock_present, "warning",
        "lock отсутствует" if not lock_present else "lock присутствует (возможен активный прогон)")

    if ui_home:
        safe = diagnosed.get("safe_mode") or {}
        watchdog = diagnosed.get("watchdog") or {}
        auth = diagnosed.get("owner_auth") or {}
        ui_state = diagnosed.get("ui_state") or {}
        add("safe_mode_off", not safe.get("enabled"), "warning",
            "safe-mode выключен" if not safe.get("enabled") else "safe-mode включён (защитный режим)")
        add("watchdog_not_triggered", not watchdog.get("triggered"), "warning",
            "watchdog не triggered" if not watchdog.get("triggered") else "watchdog triggered: нужен owner-gated reset после ремонта")
        add("owner_auth_configured", bool(auth.get("configured")), "warning",
            "owner-auth настроен" if auth.get("configured") else "owner-auth не настроен")
        state_corrupt = bool(ui_state.get("state_exists")) and not bool(ui_state.get("state_valid"))
        add("ui_state_not_corrupt", not state_corrupt, "warning",
            "state.json валиден или отсутствует" if not state_corrupt else "state.json повреждён; доступен owner-gated restore-ui-state при валидном LKG")
        add("ui_state_lkg_present", bool(ui_state.get("lkg_exists")), "warning",
            "state.json.lkg найден" if ui_state.get("lkg_exists") else "state.json.lkg отсутствует")
        modules_in_safe = bool(safe.get("enabled")) and bool(diagnosed.get("enabled_modules"))
        add("modules_disallowed_in_safe_mode", not modules_in_safe, "warning",
            "UI-модули не активны при safe-mode" if not modules_in_safe else "UI-модули включены при safe-mode")
    else:
        add("ui_home_provided", False, "warning",
            "ui-home не указан; safe-mode/owner-auth/watchdog/UI LKG не проверены")

    blockers = [item["id"] for item in checks if not item["ok"] and item["severity"] == "blocked"]
    warnings = [item["id"] for item in checks if not item["ok"] and item["severity"] != "blocked"]
    verdict = "blocked" if blockers else ("degraded" if warnings else "ok")
    return {
        "schema": CHECK_SCHEMA,
        "read_only": True,
        "model_used": False,
        "network_used": False,
        "root": diagnosed.get("root"),
        "ui_home": diagnosed.get("ui_home"),
        "verdict": verdict,
        "blockers": blockers,
        "warnings": warnings,
        "checks": checks,
        "suggestions": diagnosed.get("suggestions", []),
        "note": "Host-level read-only check: не запускает/не останавливает активные UI/комнату/QEMU и не выполняет ремонт; owner-gated действия остаются явными.",
    }


def rescue_last_error(root: str | Path) -> list[dict]:
    base = Path(root)
    hits: list[dict] = []
    pattern = re.compile(r"(?i)\b(error|failed|fail|unknown|exception|traceback)\b")
    for name in LOG_FILES:
        path = base / name
        if not path.exists():
            continue
        lines = _tail(path, MAX_TAIL).splitlines()
        for number, line in enumerate(lines, 1):
            if pattern.search(line):
                hits.append({"file": name, "line": number, "text": redact(line)[:800]})
    return hits[-20:]


def rescue_list_lkg(root: str | Path) -> list[dict]:
    return _lkg(Path(root))


def rescue_export(root: str | Path, out: str | Path, ui_home: str | Path | None = None) -> Path:
    """Записать диагностический JSON в явно указанный файл; root не меняется."""
    base = Path(root)
    target = Path(out)
    payload = {
        "status": rescue_status(base, ui_home=ui_home),
        "logs": rescue_logs(base, tail=80),
        "last_errors": rescue_last_error(base),
        "schema": RESCUE_SCHEMA,
        "read_only_root": True,
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


def rescue_destructive(command: str, root: str | Path) -> None:
    """Явный отказ: в этом срезе нет owner-контракта/LKG/безопасного отката."""
    if command not in DESTRUCTIVE_COMMANDS:
        raise RescueError(f"неизвестная rescue-команда: {command}")
    raise RescueError(
        f"{command}: недоступно в read-only rescue-срезе. Нужны owner-auth, LKG и "
        "безопасный откат (task-59); root не изменён.",
        exit_code=2,
    )


def rescue_safe_mode(
    ui_home: str | Path | None,
    enabled: bool,
    reason: str = "",
) -> Path | None:
    """Включить/выключить UI safe-mode: только флаг в ui-home/data, root не меняется.

    Это не owner-auth: флаг защищает от авто-действий UI (модули/авто-ask/
    continuous/авто-цель), но не является криптографическим подтверждением.
    """
    if not ui_home:
        raise RescueError("safe-mode требует --ui-home <дом UI>; root не изменён")
    flag = Path(ui_home) / "data" / "safe-mode"
    if enabled:
        flag.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "enabled": True,
            "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "reason": redact(reason)[:200],
            "note": "UI применяет на старте; rescue safe-mode --off снимает флаг",
        }
        flag.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return flag
    flag.unlink(missing_ok=True)
    return None


def rescue_safe_mode_off(ui_home: str | Path | None, passphrase: str) -> None:
    """Снять safe-mode можно только после owner-auth; флаг не меняется при отказе."""
    if not verify_owner_auth(ui_home, passphrase):
        raise RescueError(
            "safe-mode --off: owner-auth неверный или не настроен; флаг не изменён",
            exit_code=2,
        )
    rescue_safe_mode(ui_home, False)


def restore_ui_state(ui_home: str | Path | None, passphrase: str) -> dict:
    """Owner-gated восстановление UI state из state.json.lkg.

    Только UI state; root/intake/history/остальные файлы не меняются. Текущий
    state сохраняется в state.json.pre-restore-*; аудит — ui-home/data/rescue-audit.jsonl.
    Требует настроенный owner-auth и верный пароль; иначе state не меняется.
    """
    if not ui_home:
        raise RescueError("restore-ui-state требует --ui-home <дом UI>")
    base = Path(ui_home) / "data"
    state = base / "state.json"
    lkg = base / "state.json.lkg"
    if not verify_owner_auth(ui_home, passphrase):
        raise RescueError("restore-ui-state: owner-auth неверный или не настроен; state не изменён", exit_code=2)
    if not lkg.is_file():
        raise RescueError("restore-ui-state: нет state.json.lkg; state не изменён", exit_code=2)
    try:
        lkg_data = json.loads(lkg.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise RescueError(f"restore-ui-state: state.json.lkg не читается как JSON: {error}", exit_code=2) from error
    if not isinstance(lkg_data, dict):
        raise RescueError("restore-ui-state: state.json.lkg не JSON-объект; state не изменён", exit_code=2)

    backup: Path | None = None
    if state.is_file():
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = base / f"state.json.pre-restore-{stamp}"
        counter = 1
        while backup.exists():
            backup = base / f"state.json.pre-restore-{stamp}-{counter}"
            counter += 1
        shutil.copy2(state, backup)

    tmp = base / "state.json.restore.tmp"
    tmp.write_bytes(lkg.read_bytes())
    os.replace(tmp, state)
    audit = {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "action": "restore-ui-state",
        "result": "ok",
        "backup": backup.name if backup else None,
        "source": "state.json.lkg",
    }
    audit_path = base / "rescue-audit.jsonl"
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    with audit_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(audit, ensure_ascii=False) + "\n")
    return {"state": str(state), "backup": str(backup) if backup else None, "audit": str(audit_path)}


def restore_image_lkg(root: str | Path, ui_home: str | Path | None, passphrase: str) -> dict:
    """Owner-gated откат образа комнаты на acc.img.lkg.

    Меняет только core-rs/acc.img: текущий образ сохраняется в
    acc.img.pre-restore-*; снимает runs/accept/room-check.ok; LKG остаётся;
    аудит — ui-home/data/rescue-audit.jsonl. Требует настроенный owner-auth.
    Проверка active-guard (активный root/прогон) — на стороне rescue CLI.
    """
    if not ui_home:
        raise RescueError("restore-image требует --ui-home <дом UI>")
    base = Path(root)
    core = base / "core-rs"
    image = core / "acc.img"
    lkg = core / "acc.img.lkg"
    if not verify_owner_auth(ui_home, passphrase):
        raise RescueError("restore-image: owner-auth неверный или не настроен; образ не изменён", exit_code=2)
    if not lkg.is_file():
        raise RescueError("restore-image: нет acc.img.lkg; образ не изменён", exit_code=2)
    stamp = base / "runs" / "accept" / "room-check.ok"
    backup: Path | None = None
    if image.is_file():
        stamp_name = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = core / f"acc.img.pre-restore-{stamp_name}"
        counter = 1
        while backup.exists():
            backup = core / f"acc.img.pre-restore-{stamp_name}-{counter}"
            counter += 1
        shutil.copy2(image, backup)
    tmp = core / "acc.img.restore.tmp"
    shutil.copy2(lkg, tmp)
    os.replace(tmp, image)
    stamp.unlink(missing_ok=True)
    audit = {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "action": "restore-image",
        "result": "ok",
        "backup": backup.name if backup else None,
        "source": "acc.img.lkg",
    }
    audit_path = Path(ui_home) / "data" / "rescue-audit.jsonl"
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    with audit_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(audit, ensure_ascii=False) + "\n")
    return {
        "image": str(image),
        "backup": str(backup) if backup else None,
        "audit": str(audit_path),
        "stamp_removed": not stamp.exists(),
    }


def disable_ui_extension(ui_home: str | Path | None, module_id: str, passphrase: str) -> dict:
    """Owner-gated отключение UI-модуля: убрать id из enabled-списка (LKG+аудит).

    Манифест, история и root не меняются. UI увидит изменение enabled-файла
    (при открытой панели «Модули» — без рестарта; иначе после перезапуска).
    """
    if not ui_home:
        raise RescueError("disable-extension требует --ui-home <дом UI>")
    if not isinstance(module_id, str) or not module_id.strip():
        raise RescueError("disable-extension: нужен --id <module-id>")
    if not verify_owner_auth(ui_home, passphrase):
        raise RescueError(
            "disable-extension: owner-auth неверный или не настроен; enabled-список не изменён",
            exit_code=2,
        )
    base = Path(ui_home) / "data"
    path = base / "ui-modules-enabled.json"
    lkg = path.with_suffix(".json.lkg")
    if not path.is_file():
        return {"changed": False, "reason": "ui-modules-enabled.json отсутствует", "enabled": []}
    try:
        ids = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise RescueError(f"disable-extension: enabled-файл не читается: {error}", exit_code=2) from error
    if not isinstance(ids, list) or not all(isinstance(item, str) for item in ids):
        raise RescueError("disable-extension: enabled-файл не список строк", exit_code=2)
    if module_id not in ids:
        return {"changed": False, "reason": "id не включён", "enabled": ids}
    shutil.copy2(path, lkg)
    remaining = [item for item in ids if item != module_id]
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(remaining, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)
    audit = {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "action": "disable-extension",
        "module_id": module_id,
        "result": "ok",
    }
    audit_path = base / "rescue-audit.jsonl"
    with audit_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(audit, ensure_ascii=False) + "\n")
    return {"changed": True, "enabled": remaining, "lkg": str(lkg), "audit": str(audit_path)}
