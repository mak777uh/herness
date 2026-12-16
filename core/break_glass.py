"""T-235 / D-83: owner break-glass — локальный owner-only вход восстановления.

Работает на хосте без UI, комнаты, QEMU, модели и сети. Требует owner-auth для
любого действия, кроме read-only `status`. Оркестрирует уже проверенные
операции rescue (safe-mode, restore-ui-state, restore-image, disable-extension,
watchdog reset), ничего не делает с self-extension/state напрямую и не
печатает/не хранит пароль. Каждое действие/отказ пишется в rescue-audit.jsonl.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .owner_auth import owner_auth_status, verify_owner_auth
from .rescue import (
    DISABLE_EXTENSION_COMMAND,
    RescueError,
    disable_ui_extension,
    redact,
    rescue_safe_mode,
    restore_image_lkg,
    restore_ui_state,
)
from .watchdog import reset_watchdog, watchdog_status

BREAK_GLASS_ACTIONS = (
    "safe-mode-on",
    "safe-mode-off",
    "restore-ui-state",
    "restore-image",
    "disable-extension",
    "disable-all-extensions",
    "reset-watchdog",
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _audit(ui_home: str | Path, action: str, result: str, reason: str = "", **extra: Any) -> None:
    base = Path(ui_home) / "data"
    base.mkdir(parents=True, exist_ok=True)
    record: dict[str, Any] = {
        "at": _now(), "action": f"break-glass.{action}", "result": result,
        "reason": redact(str(reason))[:200],
    }
    record.update(extra)
    with (base / "rescue-audit.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def _enabled_read(ui_home: str | Path) -> dict:
    path = Path(ui_home) / "data" / "ui-modules-enabled.json"
    if not path.is_file():
        return {"path": str(path), "exists": False, "enabled": [], "error": ""}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list) or not all(isinstance(item, str) for item in data):
            raise ValueError("не список строк")
    except (OSError, ValueError) as error:
        return {"path": str(path), "exists": True, "enabled": [], "error": type(error).__name__}
    return {"path": str(path), "exists": True, "enabled": data, "error": ""}


def _safe_mode(ui_home: str | Path) -> dict:
    path = Path(ui_home) / "data" / "safe-mode"
    if not path.is_file():
        return {"enabled": False, "path": str(path)}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        payload = {}
    if not isinstance(payload, dict):
        payload = {}
    return {
        "enabled": True, "path": str(path), "at": payload.get("at"),
        "reason": redact(str(payload.get("reason", "")))[:200],
    }


def _audit_tail(ui_home: str | Path, limit: int = 8) -> list[dict]:
    path = Path(ui_home) / "data" / "rescue-audit.jsonl"
    if not path.is_file():
        return []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()[-limit:]
    except OSError:
        return []
    out: list[dict] = []
    for line in lines:
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict):
            out.append({k: item.get(k) for k in ("at", "action", "result", "reason") if k in item})
    return out


def break_glass_status(ui_home: str | Path | None, root: str | Path | None = None) -> dict:
    """Read-only снимок для break-glass: что сломано и что доступно. Без секретов."""
    if not ui_home:
        raise RescueError("break-glass status требует --ui-home <дом UI>")
    base = Path(ui_home)
    result: dict[str, Any] = {
        "schema": "herness.break-glass-status.v1",
        "at": _now(),
        "ui_home": str(base),
        "owner_auth": owner_auth_status(base),
        "safe_mode": _safe_mode(base),
        "watchdog": watchdog_status(base),
        "enabled_modules": _enabled_read(base),
        "ui_state_lkg": (base / "data" / "state.json.lkg").is_file(),
        "audit_tail": _audit_tail(base),
        "actions": list(BREAK_GLASS_ACTIONS),
        "read_only": True,
    }
    if root:
        from .rescue import rescue_status
        status = rescue_status(root, ui_home=base)
        result["root"] = {
            "root": str(Path(root)),
            "image": status.get("image"),
            "image_lkg": status.get("image_lkg"),
            "pending_intake": status.get("pending_intake", []),
            "lock_present": status.get("lock_present", False),
            "lkg": status.get("lkg", []),
        }
    return result


def break_glass_action(ui_home: str | Path | None, action: str, passphrase: str, *,
                       root: str | Path | None = None, module_id: str | None = None,
                       reason: str = "", state_file: str | Path | None = None) -> dict:
    """Owner-only восстановительное действие. При неверном auth — отказ + audit."""
    if not ui_home:
        raise RescueError("break-glass требует --ui-home <дом UI>")
    if action not in BREAK_GLASS_ACTIONS:
        raise RescueError(f"break-glass: неизвестное действие {action}")
    if not verify_owner_auth(ui_home, passphrase):
        _audit(ui_home, action, "refused", "owner-auth неверный или не настроен")
        raise RescueError(
            f"break-glass {action}: owner-auth неверный или не настроен; ничего не изменено",
            exit_code=2,
        )
    clean_reason = redact(str(reason))[:200]
    try:
        if action == "safe-mode-on":
            flag = rescue_safe_mode(ui_home, True, clean_reason or "break-glass")
            result: dict[str, Any] = {"safe_mode": str(flag) if flag else None}
        elif action == "safe-mode-off":
            rescue_safe_mode(ui_home, False)
            result = {"safe_mode": False}
        elif action == "restore-ui-state":
            result = restore_ui_state(ui_home, passphrase)
        elif action == "restore-image":
            if not root:
                raise RescueError("break-glass restore-image требует --root <корень>")
            from bin import active_guard  # lazy: только для проверки активного root
            reasons = active_guard.detect(Path(root))
            if reasons:
                _audit(ui_home, action, "refused", "active-guard: " + "; ".join(reasons))
                raise RescueError(
                    "break-glass restore-image: активный прогон/pending intake — " + "; ".join(reasons),
                    exit_code=2,
                )
            result = restore_image_lkg(root, ui_home, passphrase)
        elif action == "disable-extension":
            if not module_id:
                raise RescueError("break-glass disable-extension требует --id <module-id>")
            result = disable_ui_extension(ui_home, module_id, passphrase)
        elif action == "disable-all-extensions":
            enabled = _enabled_read(ui_home)
            if enabled["error"]:
                raise RescueError(f"break-glass disable-all: enabled-файл не читается: {enabled['error']}")
            if not enabled["exists"]:
                result = {"changed": False, "disabled": [], "reason": "enabled-файл отсутствует"}
            else:
                disabled: list[dict] = []
                for item in list(enabled["enabled"]):
                    disabled.append({"id": item, "result": disable_ui_extension(ui_home, item, passphrase)})
                result = {"changed": bool(disabled), "disabled": disabled}
        elif action == "reset-watchdog":
            result = reset_watchdog(ui_home, passphrase, state_file=state_file)
        else:  # pragma: no cover — actions проверены выше
            raise RescueError(f"break-glass: неизвестное действие {action}")
    except RescueError as error:
        # отказы внутри restore/disable уже могли быть записаны; фиксируем итог без секретов
        _audit(ui_home, action, "refused", str(error))
        raise
    _audit(ui_home, action, "ok", clean_reason)
    return {"action": action, "ok": True, "result": result, "audit": "data/rescue-audit.jsonl"}
