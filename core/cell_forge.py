"""D-92/task-43 slice 1: cell forge spec/owner-approval registry.

Только контракт и owner-гейт: агент/владелец может предложить манифест ячейки
(строгий read-only capability), владелец подтверждает его паролем owner-auth.
**Исполнения ячейки, сборки кода и UI-интеграции здесь нет** — это безопасный
фундамент для следующего среза. Секретов/ключей в манифесте нет.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .owner_auth import verify_owner_auth

SCHEMA = "herness.cell-spec.v1"
ALLOWED_TOOLS = ("read", "list", "search")
MAX_PROMPT = 4000
MAX_DESCRIPTION = 160
MAX_NAME = 80
MAX_CALLS = 8
_TOP_FIELDS = {"schema", "id", "name", "version", "description", "prompt", "capabilities", "budget"}
_CAP_FIELDS = {"tools", "write", "shell", "network"}
_BUDGET_FIELDS = {"max_calls"}


class CellForgeError(ValueError):
    pass


def _slug(value: Any) -> bool:
    return (
        isinstance(value, str)
        and 0 < len(value) <= 64
        and bool(re.fullmatch(r"[a-z0-9][a-z0-9._-]*", value))
    )


def _version(value: Any) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"\d+\.\d+\.\d+", value))


def validate_cell_spec(spec: Any) -> None:
    if not isinstance(spec, dict):
        raise CellForgeError("манифест должен быть JSON-объектом")
    if set(spec) != _TOP_FIELDS:
        unknown = sorted(set(spec) - _TOP_FIELDS)
        missing = sorted(_TOP_FIELDS - set(spec))
        raise CellForgeError(f"поля манифеста: неизвестные={unknown}, отсутствуют={missing}")
    if spec["schema"] != SCHEMA:
        raise CellForgeError(f"schema должен быть {SCHEMA}")
    if not _slug(spec["id"]):
        raise CellForgeError("id: [a-z0-9][a-z0-9._-]*, до 64 символов")
    if not _version(spec["version"]):
        raise CellForgeError("version: ожидалась x.y.z")
    for field, limit in (("name", MAX_NAME), ("description", MAX_DESCRIPTION)):
        value = spec[field]
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            raise CellForgeError(f"{field}: непустое, до {limit} символов")
    prompt = spec["prompt"]
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > MAX_PROMPT:
        raise CellForgeError(f"prompt: непустой, до {MAX_PROMPT} символов")

    capabilities = spec["capabilities"]
    if not isinstance(capabilities, dict) or set(capabilities) != _CAP_FIELDS:
        raise CellForgeError(f"capabilities: ровно поля {sorted(_CAP_FIELDS)}")
    tools = capabilities["tools"]
    if not isinstance(tools, list) or not tools or not all(isinstance(t, str) for t in tools):
        raise CellForgeError("capabilities.tools: непустой список строк")
    if len(set(tools)) != len(tools):
        raise CellForgeError("capabilities.tools: дубли")
    bad_tools = [t for t in tools if t not in ALLOWED_TOOLS]
    if bad_tools:
        raise CellForgeError(f"capabilities.tools: запрещённые инструменты {bad_tools}; допустимо {list(ALLOWED_TOOLS)}")
    for name in ("write", "shell", "network"):
        if capabilities[name] is not False:
            raise CellForgeError(f"capabilities.{name}: должно быть false (slice 1 только read-only)")

    budget = spec["budget"]
    if not isinstance(budget, dict) or set(budget) != _BUDGET_FIELDS:
        raise CellForgeError(f"budget: ровно поля {sorted(_BUDGET_FIELDS)}")
    max_calls = budget["max_calls"]
    if isinstance(max_calls, bool) or not isinstance(max_calls, int) or not (1 <= max_calls <= MAX_CALLS):
        raise CellForgeError(f"budget.max_calls: целое 1..{MAX_CALLS}")


def _canonical(spec: dict) -> str:
    return json.dumps(spec, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def spec_digest(spec: dict) -> str:
    return "sha256:" + hashlib.sha256(_canonical(spec).encode("utf-8")).hexdigest()


def _base(ui_home: str | Path) -> Path:
    return Path(ui_home) / "data" / "cell-forge"


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _audit(base: Path, action: str, cell_id: str, version: str, digest: str, result: str = "ok") -> None:
    base.mkdir(parents=True, exist_ok=True)
    record = {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "action": action,
        "id": cell_id,
        "version": version,
        "digest": digest,
        "result": result,
    }
    with (base / "audit.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def propose_cell(ui_home: str | Path, spec: dict) -> Path:
    """Предложить ячейку/владельцу; owner-auth не требуется, исполнения нет."""
    validate_cell_spec(spec)
    base = _base(ui_home)
    pending = base / "pending"
    approved = base / "approved"
    if (pending / f"{spec['id']}.json").exists() or (approved / f"{spec['id']}.json").exists():
        raise CellForgeError(f"cell {spec['id']} уже предложена/одобрена")
    pending.mkdir(parents=True, exist_ok=True)
    target = pending / f"{spec['id']}.json"
    tmp = target.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, target)
    _audit(base, "propose", spec["id"], spec["version"], spec_digest(spec))
    return target


def approve_cell(ui_home: str | Path, cell_id: str, passphrase: str) -> Path:
    """Owner-подтверждение предложенной ячейки; исполнения/регистрации в UI нет."""
    if not verify_owner_auth(ui_home, passphrase):
        raise CellForgeError("approve: owner-auth неверный или не настроен; предложение не изменено")
    base = _base(ui_home)
    pending = base / "pending" / f"{cell_id}.json"
    if not pending.is_file():
        raise CellForgeError(f"approve: нет предложения {cell_id}")
    spec = _load_json(pending)
    validate_cell_spec(spec)
    approved_dir = base / "approved"
    approved_dir.mkdir(parents=True, exist_ok=True)
    target = approved_dir / f"{cell_id}.json"
    tmp = target.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, target)
    pending.unlink()
    _audit(base, "approve", spec["id"], spec["version"], spec_digest(spec))
    return target


def revoke_cell(ui_home: str | Path, cell_id: str, passphrase: str) -> Path:
    if not verify_owner_auth(ui_home, passphrase):
        raise CellForgeError("revoke: owner-auth неверный или не настроен; ячейка не изменена")
    base = _base(ui_home)
    approved = base / "approved" / f"{cell_id}.json"
    if not approved.is_file():
        raise CellForgeError(f"revoke: нет одобренной ячейки {cell_id}")
    spec = _load_json(approved)
    validate_cell_spec(spec)
    revoked_dir = base / "revoked"
    revoked_dir.mkdir(parents=True, exist_ok=True)
    target = revoked_dir / f"{cell_id}.json"
    os.replace(approved, target)
    _audit(base, "revoke", spec["id"], spec["version"], spec_digest(spec))
    return target


def list_cells(ui_home: str | Path) -> dict:
    base = _base(ui_home)
    result: dict[str, list[str]] = {}
    for status in ("pending", "approved", "revoked"):
        items = []
        folder = base / status
        if folder.is_dir():
            for path in sorted(folder.glob("*.json")):
                try:
                    spec = _load_json(path)
                    validate_cell_spec(spec)
                except (OSError, ValueError):
                    continue
                items.append(f"{spec['id']}@{spec['version']}")
        result[status] = items
    return result
