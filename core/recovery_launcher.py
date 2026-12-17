"""T-286 / D-83: recovery launcher foundation (read-only decision + protective safe mode).

This is the host-side pre-launch gate for a future outer launcher. It decides
L0 normal / L1 safe-mode / L2 rescue from existing root, watchdog, safe-mode,
UI state/LKG and declarative module manifests. It never spawns a process, never
uses a model/network, never resets owner-gated state and never launches a
broken profile in a loop. ``apply`` only writes the protective UI safe-mode
flag (if L1) and an audit-style decision file inside ui_home; exiting safe
mode, restoring UI state/image and resetting watchdog remain owner-gated.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import rescue
from .watchdog import watchdog_status

SCHEMA = "herness.recovery-launch.v1"
MODULE_SCHEMA = "herness.ui-module.v1"
EXIT_NORMAL = 0
EXIT_SAFE_MODE = 10
EXIT_RESCUE = 20


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _read_json(path: Path) -> tuple[Any, str]:
    try:
        return json.loads(path.read_text(encoding="utf-8")), ""
    except OSError as error:
        return None, type(error).__name__
    except ValueError as error:
        return None, f"json:{type(error).__name__}"


def _manifest_digest(manifest: dict) -> str:
    body = {k: v for k, v in manifest.items() if k != "digest"}
    text = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def _validate_manifest(path: Path) -> tuple[bool, str, str]:
    data, error = _read_json(path)
    if error:
        return False, f"manifest_unreadable:{error}", ""
    if not isinstance(data, dict):
        return False, "manifest_not_object", ""
    if data.get("schema") != MODULE_SCHEMA:
        return False, "manifest_schema", ""
    ident = data.get("id")
    if not isinstance(ident, str) or not ident:
        return False, "manifest_id", ""
    if data.get("digest") != _manifest_digest(data):
        return False, "manifest_digest", ident
    if data.get("permissions") != ["declarative"]:
        return False, "manifest_permissions", ident
    actions = data.get("actions")
    if not isinstance(actions, list) or not actions:
        return False, "manifest_actions", ident
    return True, "", ident


def _modules_health(ui_home: Path) -> dict:
    data = ui_home / "data"
    enabled_path = data / "ui-modules-enabled.json"
    modules_dir = data / "ui-modules"
    enabled: list[str] = []
    enabled_valid = True
    enabled_exists = enabled_path.exists()
    enabled_error = ""
    if enabled_exists:
        value, error = _read_json(enabled_path)
        if error or not isinstance(value, list) or not all(isinstance(x, str) for x in value):
            enabled_valid = False
            enabled_error = error or "not_list_of_strings"
        else:
            enabled = [str(x) for x in value]
    manifests: dict[str, str] = {}
    manifest_errors: list[str] = []
    if modules_dir.is_dir():
        for path in sorted(modules_dir.glob("*.json")):
            ok, err, ident = _validate_manifest(path)
            if ok:
                if ident in manifests:
                    manifest_errors.append(f"{path.name}:duplicate_id:{ident}")
                else:
                    manifests[ident] = str(path)
            else:
                manifest_errors.append(f"{path.name}:{err}")
    missing_enabled = sorted(x for x in enabled if x not in manifests)
    return {
        "enabled_path": str(enabled_path),
        "enabled_exists": enabled_exists,
        "enabled_valid": enabled_valid,
        "enabled_error": enabled_error,
        "enabled": enabled,
        "modules_dir": str(modules_dir),
        "manifest_count": len(manifests),
        "manifest_errors": manifest_errors,
        "missing_enabled": missing_enabled,
    }


def _state_health(ui_home: Path) -> dict:
    data = ui_home / "data"
    state = data / "state.json"
    lkg = data / "state.json.lkg"
    result = {
        "state_exists": state.is_file(),
        "state_valid": None,
        "lkg_exists": lkg.is_file(),
        "lkg_valid": None,
        "error": "",
    }
    if state.is_file():
        value, error = _read_json(state)
        result["state_valid"] = not error and isinstance(value, dict)
        if error:
            result["error"] = error
        elif not isinstance(value, dict):
            result["error"] = "not_object"
    if lkg.is_file():
        value, error = _read_json(lkg)
        result["lkg_valid"] = not error and isinstance(value, dict)
    return result


def evaluate_launch(root: str | Path, ui_home: str | Path | None, *,
                    state_file: str | Path | None = None) -> dict:
    """Return a deterministic L0/L1/L2 decision; no writes, no subprocess/network/model."""
    root_p = Path(root)
    ui_p = Path(ui_home) if ui_home else None
    reasons: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []

    def add_reason(code: str, detail: str = "") -> None:
        reasons.append({"code": code, "detail": detail})

    if not root_p.is_dir():
        add_reason("root_missing", str(root_p))
    image = root_p / "core-rs" / "acc.img"
    image_lkg = root_p / "core-rs" / "acc.img.lkg"
    image_exists = image.is_file()
    lkg_exists = image_lkg.is_file()
    if root_p.is_dir() and not image_exists:
        add_reason("image_missing", "core-rs/acc.img")
    if root_p.is_dir() and not lkg_exists:
        warnings.append({"code": "image_lkg_missing", "detail": "core-rs/acc.img.lkg отсутствует; rollback-only LKG недоступен"})
    if ui_p is None or not ui_p.is_dir():
        add_reason("ui_home_missing", str(ui_p) if ui_p else "ui-home не задан")
    safe_info: dict[str, Any] = {"enabled": False}
    watchdog: dict[str, Any] | None = None
    state: dict[str, Any] | None = None
    modules: dict[str, Any] | None = None
    if ui_p is not None and ui_p.is_dir():
        safe_flag = ui_p / "data" / "safe-mode"
        safe_info = {"enabled": safe_flag.is_file(), "path": str(safe_flag)}
        if safe_info["enabled"]:
            add_reason("safe_mode_active", "UI safe-mode flag is set; owner-auth required to exit")
        try:
            watchdog = watchdog_status(ui_p, state_file)
            if watchdog.get("corrupt"):
                add_reason("watchdog_state_corrupt", str(watchdog.get("state_path", "")))
            if watchdog.get("triggered"):
                add_reason("watchdog_triggered", str(watchdog.get("last_reason", "")))
        except Exception as error:  # noqa: BLE001 — uncertain state never grants normal launch
            add_reason("watchdog_unavailable", f"{type(error).__name__}: {error}"[:160])
        state = _state_health(ui_p)
        if state.get("state_exists") and not state.get("state_valid"):
            add_reason("ui_state_invalid", f"state.json: {state.get('error') or 'bad shape'}; lkg_valid={state.get('lkg_valid')}")
            if not state.get("lkg_valid"):
                warnings.append({"code": "ui_state_lkg_unavailable", "detail": "state.json повреждён и валидного state.json.lkg нет; восстановление владельцем"})
        if state.get("lkg_exists") and state.get("lkg_valid") is False and state.get("state_valid") is not False:
            warnings.append({"code": "ui_state_lkg_invalid", "detail": "state.json.lkg не читается как JSON-объект"})
        modules = _modules_health(ui_p)
        if modules["enabled_exists"] and not modules["enabled_valid"]:
            add_reason("enabled_modules_invalid", modules["enabled_error"])
        if modules["enabled_valid"] and modules["missing_enabled"]:
            add_reason("enabled_module_invalid", ", ".join(modules["missing_enabled"]))
        if modules["manifest_errors"]:
            if modules["missing_enabled"]:
                warnings.append({"code": "module_manifest_errors", "detail": "; ".join(modules["manifest_errors"])[:240]})
            else:
                warnings.append({"code": "module_manifest_errors_unused", "detail": "; ".join(modules["manifest_errors"])[:240]})
        if not (ui_p / "data" / "owner-auth.json").exists():
            warnings.append({"code": "owner_auth_not_configured", "detail": "owner-gated repair unavailable until rescue owner-auth --setup"})

    if any(x["code"] in {"root_missing", "image_missing", "ui_home_missing", "watchdog_unavailable"} for x in reasons):
        mode, action = "L2", "rescue"
    elif reasons:
        mode, action = "L1", "safe_mode"
    else:
        mode, action = "L0", "normal"

    # Do not diagnose root internals in a way that writes; this read-only call is
    # optional for hints and deliberately ignored if the root is unavailable.
    owner_actions: list[dict[str, str]] = []
    if mode == "L1":
        owner_actions.append({"action": "fix_reason_then_owner_break_glass",
                              "hint": "исправьте причину; затем break_glass safe-mode-off --ui-home <ui-home> (owner-auth)"})
        if state and state.get("state_valid") is False and state.get("lkg_valid"):
            owner_actions.append({"action": "restore-ui-state", "hint": "owner-gated restore-ui-state из state.json.lkg; launcher сам не восстанавливает state"})
        if modules and (not modules.get("enabled_valid") or modules.get("missing_enabled")):
            owner_actions.append({"action": "disable-extension", "hint": "owner-gated disable-extension/disable-all-extensions; launcher не удаляет и не правит модули"})
    elif mode == "L2":
        owner_actions.append({"action": "rescue", "hint": "rescue status / rescue-agent diagnose; owner-gated restore-image при наличии acc.img.lkg"})
    else:
        owner_actions.append({"action": "normal", "hint": "normal launch допустим; outer launcher должен сам запустить UI"})

    return {
        "schema": SCHEMA, "at": _now(), "mode": mode, "action": action,
        "reasons": reasons, "warnings": warnings,
        "root": str(root_p), "ui_home": str(ui_p) if ui_p else None,
        "image": {"path": str(image), "exists": image_exists},
        "image_lkg": {"path": str(image_lkg), "exists": lkg_exists},
        "safe_mode": {"enabled": bool(safe_info.get("enabled")), "path": safe_info.get("path", str((ui_p or Path(".")) / "data" / "safe-mode"))},
        "watchdog": watchdog, "ui_state": state, "modules": modules,
        "owner_actions": owner_actions,
        "read_only": True, "model_used": False, "network_used": False,
        "auto_retry": False, "process_spawned": False,
    }


def enforce_launch(root: str | Path, ui_home: str | Path | None, *,
                   state_file: str | Path | None = None, apply: bool = False) -> dict:
    """Evaluate and (only with apply=True) enter protective safe-mode/record decision.

    Never spawns UI/room/QEMU, never clears safe-mode, never resets watchdog,
    never restores LKG; those destructive/owner-gated actions stay separate.
    """
    plan = evaluate_launch(root, ui_home, state_file=state_file)
    plan = dict(plan)
    plan["applied"] = False
    plan["safe_mode_written"] = False
    plan["safe_mode_already_active"] = bool((plan.get("safe_mode") or {}).get("enabled"))
    plan["normal_launch_allowed"] = plan["mode"] == "L0"
    if not apply:
        plan["launch_allowed"] = plan["normal_launch_allowed"]
        return plan
    ui_p = Path(ui_home) if ui_home else None
    if plan["mode"] == "L1" and ui_p is not None and ui_p.is_dir():
        flag = ui_p / "data" / "safe-mode"
        if not flag.is_file():
            reason = "; ".join(x["code"] for x in plan["reasons"])[:200]
            rescue.rescue_safe_mode(ui_p, True, f"recovery launcher: {reason}")
            plan["safe_mode_written"] = True
        plan["safe_mode_already_active"] = flag.is_file()
    if ui_p is not None and ui_p.is_dir():
        decision = {
            "schema": SCHEMA, "at": _now(), "mode": plan["mode"], "action": plan["action"],
            "reasons": plan["reasons"], "warnings": plan["warnings"],
            "normal_launch_allowed": plan["normal_launch_allowed"],
            "safe_mode_enabled": (ui_p / "data" / "safe-mode").is_file(),
            "auto_retry": False, "process_spawned": False,
        }
        target = ui_p / "data" / "launch-decision.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(target.name + f".tmp-{os.getpid()}")
        tmp.write_text(json.dumps(decision, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, target)
        plan["decision_path"] = str(target)
    plan["applied"] = True
    plan["launch_allowed"] = plan["normal_launch_allowed"]
    return plan


def exit_code_for_mode(mode: str) -> int:
    return {"L0": EXIT_NORMAL, "L1": EXIT_SAFE_MODE, "L2": EXIT_RESCUE}.get(mode, EXIT_RESCUE)
