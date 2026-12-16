"""T-235: минимальный rescue-агент (детерминированный, без модели/сети/UI/комнаты).

Он только диагностирует и предлагает команды; ничего не пишет, не имеет shell/write
и не выполняет ремонт. Ремонт — owner-gated через `bin/break_glass.py` / `bin/rescue.py`.
Если модель/ключ/сеть недоступны, rescue-агент всё равно работает: это не LLM, а
локальный детерминированный помощник; `model_used=false`.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .owner_auth import owner_auth_status
from .rescue import redact, rescue_last_error, rescue_status
from .watchdog import watchdog_status

SCHEMA = "herness.rescue-agent.v1"


def _safe_mode(ui_home: Path) -> dict:
    path = ui_home / "data" / "safe-mode"
    if not path.is_file():
        return {"enabled": False, "path": str(path)}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        payload = {}
    if not isinstance(payload, dict):
        payload = {}
    return {"enabled": True, "path": str(path), "reason": redact(str(payload.get("reason", "")))[:200]}


def _enabled(ui_home: Path) -> list[str]:
    path = ui_home / "data" / "ui-modules-enabled.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return data if isinstance(data, list) and all(isinstance(x, str) for x in data) else []


def _valid_json(path: Path) -> bool:
    try:
        return isinstance(json.loads(path.read_text(encoding="utf-8")), dict)
    except (OSError, ValueError):
        return False


def diagnose(root: str | Path, ui_home: str | Path | None = None) -> dict:
    """Read-only diagnosis; никаких записей в root/ui/home."""
    base = Path(root)
    status = rescue_status(base, ui_home=ui_home)
    ui = Path(ui_home) if ui_home else None
    data: dict[str, Any] = {
        "schema": SCHEMA,
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "agent": "deterministic-rescue-agent",
        "model_used": False,
        "network_used": False,
        "read_only": True,
        "root": str(base),
        "root_exists": base.exists(),
        "ui_home": str(ui) if ui else None,
        "image": status.get("image"),
        "image_lkg": status.get("image_lkg"),
        "lkg": status.get("lkg", []),
        "pending_intake": status.get("pending_intake", []),
        "lock_present": status.get("lock_present", False),
        "history": status.get("history"),
        "last_errors": rescue_last_error(base)[-5:],
        "safe_mode": _safe_mode(ui) if ui else None,
        "watchdog": watchdog_status(ui) if ui else None,
        "owner_auth": owner_auth_status(ui) if ui else None,
        "enabled_modules": _enabled(ui) if ui else [],
        "ui_state": None,
        "suggestions": [],
    }
    suggestions: list[dict[str, str]] = []
    if not base.exists():
        suggestions.append({"symptom": "root отсутствует", "hint": "проверьте --root; read-only диагностика недоступна"})
    image = status.get("image", {})
    image_lkg = status.get("image_lkg", {})
    if not image.get("exists") and image_lkg.get("exists"):
        suggestions.append({"symptom": "acc.img отсутствует, LKG-образ есть",
                            "hint": "закройте UI/прогон; break_glass restore-image --root <root> --ui-home <ui>"})
    elif not image.get("exists") and not image_lkg.get("exists"):
        suggestions.append({"symptom": "acc.img и acc.img.lkg отсутствуют",
                            "hint": "нужен reinstall/сборка образа (вне этого rescue; история не удаляется)"})
    if ui:
        safe = data["safe_mode"]
        wd = data["watchdog"]
        auth = data["owner_auth"]
        if safe and safe.get("enabled"):
            suggestions.append({"symptom": "safe-mode включён (расширения/авто-действия UI отключены)",
                                "hint": "устраните причину; затем break_glass safe-mode-off --ui-home <ui> (owner-auth)"})
        if wd and wd.get("triggered"):
            suggestions.append({"symptom": "watchdog зафиксировал crash-loop/порог неуспехов",
                                "hint": "после ремонта: break_glass reset-watchdog + safe-mode-off (owner-auth); автоматического перезапуска нет"})
        if not (auth and auth.get("configured")):
            suggestions.append({"symptom": "owner-auth не настроен",
                                "hint": "rescue owner-auth --setup --ui-home <ui> (локально, владелец; пароль в env/getpass)"})
        state = ui / "data" / "state.json"
        state_lkg = ui / "data" / "state.json.lkg"
        if ui_home:
            data["ui_state"] = {
                "state_exists": state.is_file(), "state_valid": _valid_json(state) if state.is_file() else None,
                "lkg_exists": state_lkg.is_file(), "lkg_valid": _valid_json(state_lkg) if state_lkg.is_file() else None,
            }
        if state.is_file() and not _valid_json(state) and state_lkg.is_file() and _valid_json(state_lkg):
            suggestions.append({"symptom": "state.json повреждён, валидный state.json.lkg есть",
                                "hint": "закройте UI; break_glass restore-ui-state --ui-home <ui> (owner-auth; backup)"})
        if data["enabled_modules"] and safe and safe.get("enabled"):
            suggestions.append({"symptom": "UI-модули включены при safe-mode",
                                "hint": "break_glass disable-all-extensions --ui-home <ui> (owner-auth; манифесты/история сохраняются)"})
        if not data["enabled_modules"] and not (safe and safe.get("enabled")) and not (wd and wd.get("triggered")):
            suggestions.append({"symptom": "критических проблем в host-диагностике не найдено",
                                "hint": "rescue status/logs; при проблеме комнаты проверьте QEMU/acc.img/--check --deep"})
    else:
        suggestions.append({"symptom": "ui-home не указан", "hint": "добавьте --ui-home для проверки safe-mode/LKG/owner-auth/watchdog"})
    data["suggestions"] = suggestions
    data["report"] = format_report(data)
    return data


def format_report(data: dict) -> str:
    """Человекочитаемый отчёт без raw-ответов/секретов/бесконечных циклов."""
    lines = [
        "herness rescue-agent (детерминированный; модель/сеть не используются)",
        f"root: {data['root']} (exists={data['root_exists']})",
        f"acc.img: {'есть' if data['image'].get('exists') else 'нет'}; "
        f"acc.img.lkg: {'есть' if data['image_lkg'].get('exists') else 'нет'}; "
        f"LKG-объектов: {len(data['lkg'])}; pending intake: {len(data['pending_intake'])}; "
        f"lock: {data['lock_present']}",
    ]
    if data.get("ui_home"):
        safe = data.get("safe_mode") or {}
        wd = data.get("watchdog") or {}
        auth = data.get("owner_auth") or {}
        lines.append(
            f"ui-home: {data['ui_home']}; safe-mode: {'ВКЛ' if safe.get('enabled') else 'выкл'}; "
            f"owner-auth: {'настроен' if auth.get('configured') else 'НЕ настроен'}; "
            f"watchdog: failures={wd.get('failures')}/{wd.get('fail_threshold')} "
            f"triggered={wd.get('triggered')}; enabled-модули: {len(data.get('enabled_modules', []))}"
        )
        if data.get("ui_state"):
            st = data["ui_state"]
            lines.append(f"UI state: state={st['state_exists']}/{st['state_valid']}; "
                         f"LKG={st['lkg_exists']}/{st['lkg_valid']}")
    if data.get("last_errors"):
        lines.append(f"последних ошибок в логах: {len(data['last_errors'])} (детали — rescue logs/last-error)")
    lines.append("Как починить (только owner-gated команды; rescue-agent сам ничего не меняет):")
    for item in data.get("suggestions", []):
        lines.append(f"- {item['symptom']}: {item['hint']}")
    lines.append("Ограничения: это host-диагностика; активные GUI/комната/QEMU не проверяются и не перезапускаются.")
    return "\n".join(lines)
