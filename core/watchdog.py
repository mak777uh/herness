"""T-235 / D-83: watchdog — счётчик fail/успешных health-проверок и safe-mode.

Watchdog — внешний/хост-процесс (Task Scheduler/service/supervisor), не агент.
Он не перезапускает сломанный путь бесконечно: после N неуспехов в окне он
поднимает safe-mode (флаг UI) и пишет причину/счётчик в отдельное состояние.
Сброс счётчика/триггера — только owner-auth (break-glass). Watchdog не
удаляет safe-mode сам и не запускает UI/комнату/модель. Состояние по умолчанию
`<ui-home>/data/watchdog.json`; для продакшена можно вынести `--state-file` в
защищённый каталог вне agent-writable зоны. Секреты/ключи не пишутся.
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .owner_auth import verify_owner_auth
from .rescue import RescueError, redact, rescue_safe_mode

WATCHDOG_SCHEMA = "herness.watchdog.v1"
DEFAULT_FAIL_THRESHOLD = 3
DEFAULT_WINDOW_SECONDS = 300
DEFAULT_COOLDOWN_SECONDS = 300
MIN_THRESHOLD, MAX_THRESHOLD = 1, 20
MIN_WINDOW, MAX_WINDOW = 1, 86_400


def watchdog_path(ui_home: str | Path, state_file: str | Path | None = None) -> Path:
    if state_file:
        return Path(state_file)
    return Path(ui_home) / "data" / "watchdog.json"


def _now_iso(ts: float | None = None) -> str:
    ts = time.time() if ts is None else ts
    return datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec="seconds")


def _audit(ui_home: str | Path, action: str, result: str, reason: str = "", **extra: Any) -> None:
    base = Path(ui_home) / "data"
    base.mkdir(parents=True, exist_ok=True)
    record: dict[str, Any] = {
        "at": _now_iso(), "action": action, "result": result,
        "reason": redact(str(reason))[:200],
    }
    record.update(extra)
    with (base / "rescue-audit.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def _default_state() -> dict:
    return {
        "schema": WATCHDOG_SCHEMA,
        "failures": 0,
        "window_started_at": 0.0,
        "last_ok_at": None,
        "last_fail_at": None,
        "triggered": False,
        "triggered_at": None,
        "cooldown_until": 0.0,
        "fail_threshold": DEFAULT_FAIL_THRESHOLD,
        "window_seconds": DEFAULT_WINDOW_SECONDS,
        "cooldown_seconds": DEFAULT_COOLDOWN_SECONDS,
        "last_reason": "",
    }


def _load_state(path: Path) -> tuple[dict, bool]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return _default_state(), path.exists()
    if not isinstance(data, dict) or data.get("schema") != WATCHDOG_SCHEMA:
        return _default_state(), True
    state = _default_state()
    for key in state:
        if key in data:
            state[key] = data[key]
    try:
        state["failures"] = max(0, int(state["failures"]))
        state["fail_threshold"] = min(MAX_THRESHOLD, max(MIN_THRESHOLD, int(state["fail_threshold"])))
        state["window_seconds"] = min(MAX_WINDOW, max(MIN_WINDOW, int(state["window_seconds"])))
        state["cooldown_seconds"] = max(0, int(state["cooldown_seconds"]))
        state["window_started_at"] = float(state["window_started_at"])
        state["cooldown_until"] = float(state["cooldown_until"])
        state["triggered"] = bool(state["triggered"])
    except (TypeError, ValueError):
        return _default_state(), True
    return state, False


def _save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".tmp-{os.getpid()}")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _safe_mode_info(ui_home: str | Path) -> dict:
    path = Path(ui_home) / "data" / "safe-mode"
    if not path.is_file():
        return {"enabled": False, "path": str(path)}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        payload = {}
    return {
        "enabled": True, "path": str(path),
        "at": payload.get("at") if isinstance(payload, dict) else None,
        "reason": payload.get("reason") if isinstance(payload, dict) else None,
    }


def watchdog_status(ui_home: str | Path, state_file: str | Path | None = None) -> dict:
    """Read-only статус; не меняет состояние и safe-mode."""
    path = watchdog_path(ui_home, state_file)
    state, corrupt = _load_state(path)
    return {
        "schema": WATCHDOG_SCHEMA,
        "state_path": str(path),
        "corrupt": corrupt,
        "failures": state["failures"],
        "fail_threshold": state["fail_threshold"],
        "window_seconds": state["window_seconds"],
        "cooldown_seconds": state["cooldown_seconds"],
        "triggered": state["triggered"],
        "triggered_at": state["triggered_at"],
        "cooldown_until": state["cooldown_until"],
        "last_ok_at": state["last_ok_at"],
        "last_fail_at": state["last_fail_at"],
        "last_reason": state["last_reason"],
        "safe_mode": _safe_mode_info(ui_home),
        "auto_restart": False,
    }


def record_health(ui_home: str | Path | None, ok: bool, *,
                  reason: str = "", state_file: str | Path | None = None,
                  fail_threshold: int | None = None, window_seconds: int | None = None,
                  cooldown_seconds: int | None = None, now: float | None = None) -> dict:
    """Записать результат health-проверки. False после порога → safe-mode.

    Watchdog не перезапускает процесс/комнату и не снимает safe-mode сам.
    """
    if not ui_home:
        raise RescueError("watchdog: нужен --ui-home <дом UI>")
    path = watchdog_path(ui_home, state_file)
    state, corrupt = _load_state(path)
    if fail_threshold is not None:
        state["fail_threshold"] = min(MAX_THRESHOLD, max(MIN_THRESHOLD, int(fail_threshold)))
    if window_seconds is not None:
        state["window_seconds"] = min(MAX_WINDOW, max(MIN_WINDOW, int(window_seconds)))
    if cooldown_seconds is not None:
        state["cooldown_seconds"] = max(0, int(cooldown_seconds))
    now_ts = time.time() if now is None else float(now)
    clean_reason = redact(str(reason))[:200]
    if corrupt:
        _audit(ui_home, "watchdog.state_corrupt", "error", "watchdog.json не читается; счётчик начат заново")
    if ok:
        state["failures"] = 0
        state["window_started_at"] = now_ts
        state["last_ok_at"] = _now_iso(now_ts)
        state["last_reason"] = ""
        # triggered/safe-mode намеренно не сбрасываются: только owner/break-glass.
        _save_state(path, state)
        _audit(ui_home, "watchdog.ok", "ok", "", failures=0, triggered=bool(state["triggered"]))
        return watchdog_status(ui_home, state_file)
    if state["window_started_at"] <= 0 or now_ts - state["window_started_at"] > state["window_seconds"]:
        state["failures"] = 0
        state["window_started_at"] = now_ts
    state["failures"] += 1
    state["last_fail_at"] = _now_iso(now_ts)
    state["last_reason"] = clean_reason
    just_triggered = False
    if state["failures"] >= state["fail_threshold"] and not state["triggered"]:
        try:
            rescue_safe_mode(ui_home, True, f"watchdog: {state['failures']} неуспехов подряд; {clean_reason}")
        except (OSError, RescueError) as error:
            _audit(ui_home, "watchdog.trigger", "error", f"safe-mode не записан: {error}",
                   failures=state["failures"])
        else:
            state["triggered"] = True
            state["triggered_at"] = _now_iso(now_ts)
            state["cooldown_until"] = now_ts + state["cooldown_seconds"]
            just_triggered = True
            _audit(ui_home, "watchdog.trigger", "ok", clean_reason,
                   failures=state["failures"], threshold=state["fail_threshold"])
    _save_state(path, state)
    _audit(ui_home, "watchdog.fail", "ok", clean_reason, failures=state["failures"],
           triggered=bool(state["triggered"]), just_triggered=just_triggered)
    return watchdog_status(ui_home, state_file)


def reset_watchdog(ui_home: str | Path | None, passphrase: str, *,
                   state_file: str | Path | None = None) -> dict:
    """Сброс счётчика/триггера — только owner-auth; safe-mode не снимается."""
    if not ui_home:
        raise RescueError("watchdog reset требует --ui-home <дом UI>")
    if not verify_owner_auth(ui_home, passphrase):
        _audit(ui_home, "watchdog.reset", "refused", "owner-auth неверный или не настроен")
        raise RescueError("watchdog reset: owner-auth неверный или не настроен; счётчик не изменён", exit_code=2)
    path = watchdog_path(ui_home, state_file)
    state, _corrupt = _load_state(path)
    state["failures"] = 0
    state["window_started_at"] = 0.0
    state["triggered"] = False
    state["triggered_at"] = None
    state["cooldown_until"] = 0.0
    state["last_reason"] = ""
    _save_state(path, state)
    _audit(ui_home, "watchdog.reset", "ok", "", state_path=str(path))
    return watchdog_status(ui_home, state_file)
