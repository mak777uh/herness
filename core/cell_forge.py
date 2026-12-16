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
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .owner_auth import verify_owner_auth

ROOT = Path(__file__).resolve().parents[1]

SCHEMA = "herness.cell-spec.v1"
ALLOWED_TOOLS = ("read", "list", "search")
MAX_PROMPT = 4000
MAX_DESCRIPTION = 160
MAX_NAME = 80
MAX_CALLS = 8
MAX_INPUT_FILES = 200
MAX_INPUT_BYTES = 5_000_000
MAX_TIMEOUT_SEC = 60.0
_RUN_WORKER = "read/list/search sandbox worker"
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


def _audit(base: Path, action: str, cell_id: str, version: str, digest: str,
           result: str = "ok", **extra: Any) -> None:
    base.mkdir(parents=True, exist_ok=True)
    record = {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "action": action,
        "id": cell_id,
        "version": version,
        "digest": digest,
        "result": result,
    }
    record.update(extra)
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


def _copy_input(input_path: str | Path, sandbox: Path) -> dict:
    """Скопировать вход в temp-песочницу; оригинал только читается. Симлинки не
    переносятся (граница данных), размеры/число файлов ограничены."""
    src = Path(input_path)
    if src.is_symlink():
        raise CellForgeError("input: симлинк не принимается")
    if not src.exists():
        raise CellForgeError("input: путь не существует")
    dst = sandbox / "input"
    if src.is_file():
        size = src.stat().st_size
        if size > MAX_INPUT_BYTES:
            raise CellForgeError(f"input: файл больше {MAX_INPUT_BYTES} байт")
        shutil.copyfile(src, dst)
        return {"kind": "file", "files": 1, "bytes": size}
    if not src.is_dir():
        raise CellForgeError("input: ожидался файл или каталог")
    dst.mkdir(parents=True, exist_ok=True)
    files = 0
    total = 0
    for root, dirs, names in os.walk(src, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not (Path(root) / d).is_symlink())
        for name in sorted(names):
            path = Path(root) / name
            if path.is_symlink() or not path.is_file():
                continue
            size = path.stat().st_size
            files += 1
            total += size
            if files > MAX_INPUT_FILES:
                raise CellForgeError(f"input: больше {MAX_INPUT_FILES} файлов")
            if total > MAX_INPUT_BYTES:
                raise CellForgeError(f"input: больше {MAX_INPUT_BYTES} байт")
            rel = path.relative_to(src)
            target = dst / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
    return {"kind": "dir", "files": files, "bytes": total}


def run_cell(
    ui_home: str | Path,
    cell_id: str,
    input_path: str | Path,
    *,
    query: str = "",
    timeout: float = 10.0,
    worker: str | Path | None = None,
    temp_parent: str | Path | None = None,
) -> dict:
    """D-92/task-43 slice 2: исполнить одобренную read-only ячейку в temp-песочнице.

    Только `read`/`list`/`search` по копии `input_path`; `write`/`shell`/`network`
    запрещены манифестом и Python-guard'ом воркера. Worker получает минимум env,
    не видит промпт/ключи/UI; audit — только метаданные (id/version/digest/result/
    calls/duration), без содержимого. Temp-каталог удаляется в finally; при
    timeout/бюджете/ошибке возвращается статус, а не молчаливый успех.
    """
    base = _base(ui_home)
    if not _slug(cell_id):
        raise CellForgeError("run: неверный id ячейки")
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or not (0 < timeout <= MAX_TIMEOUT_SEC):
        raise CellForgeError(f"run: timeout должен быть 0 < t <= {MAX_TIMEOUT_SEC}")
    if not isinstance(query, str) or len(query) > 200:
        raise CellForgeError("run: query — строка до 200 символов")
    approved = base / "approved" / f"{cell_id}.json"
    if not approved.is_file():
        _audit(base, "run", cell_id, "", "", result="refused", reason="not_approved")
        raise CellForgeError(f"run: нет одобренной ячейки {cell_id}")
    try:
        spec = _load_json(approved)
        validate_cell_spec(spec)
    except (OSError, ValueError) as error:
        _audit(base, "run", cell_id, "", "", result="refused", reason="invalid_spec")
        raise CellForgeError(f"run: манифест не прошёл проверку: {error}") from error
    tools = list(spec["capabilities"]["tools"])
    max_calls = int(spec["budget"]["max_calls"])
    started = time.monotonic()
    sandbox: Path | None = None
    input_info = {"kind": "unknown", "files": 0, "bytes": 0}
    status = "error"
    calls = 0
    payload: dict = {}
    violation: str | None = None
    audit_written = False
    worker_rc: int | None = None
    try:
        sandbox = Path(tempfile.mkdtemp(
            prefix="herness-cell-run-",
            dir=str(temp_parent) if temp_parent is not None else None,
        ))
        try:
            input_info = _copy_input(input_path, sandbox)
        except CellForgeError as error:
            _audit(base, "run", spec["id"], spec["version"], spec_digest(spec),
                   result="refused", reason="invalid_input", detail=str(error)[:120])
            raise
        worker_path = Path(worker) if worker is not None else ROOT / "bin" / "cell_worker.py"
        if not worker_path.is_file():
            raise CellForgeError("run: воркер не найден")
        child_env = {
            "PATH": os.environ.get("PATH", ""),
            "PYTHONPATH": str(ROOT),
            "PYTHONIOENCODING": "utf-8",
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        if os.name == "nt":
            child_env["SYSTEMROOT"] = os.environ.get("SYSTEMROOT", r"C:\Windows")
            child_env["TEMP"] = str(sandbox)
            child_env["TMP"] = str(sandbox)
        cmd = [
            sys.executable, "-B", str(worker_path),
            "--sandbox", str(sandbox), "--input", "input",
            "--tools", ",".join(tools), "--query", query,
            "--max-calls", str(max_calls),
        ]
        try:
            proc = subprocess.run(
                cmd, cwd=str(sandbox), timeout=float(timeout), capture_output=True,
                text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
                env=child_env,
            )
            parsed: dict | None = None
            worker_rc = proc.returncode
            for line in reversed((proc.stdout or "").splitlines()):
                text = line.strip()
                if not text.startswith("{"):
                    continue
                try:
                    candidate = json.loads(text)
                except ValueError:
                    continue
                if isinstance(candidate, dict):
                    parsed = candidate
                    break
            if parsed is None:
                status = "error"
                payload = {"error": "invalid_worker_output", "worker_rc": proc.returncode}
            else:
                payload = parsed
                raw_calls = parsed.get("calls", 0)
                calls = raw_calls if isinstance(raw_calls, int) and not isinstance(raw_calls, bool) else 0
                violation = parsed.get("violation") if isinstance(parsed.get("violation"), str) else None
                worker_status = parsed.get("status")
                if calls > max_calls or calls < 0:
                    status = "denied"
                    violation = "call_budget_exceeded"
                    payload = {"status": "denied", "violation": violation, "calls": calls}
                elif worker_status in ("ok", "budget_exhausted", "denied", "error"):
                    status = worker_status
                else:
                    status = "error"
                    payload = {"error": "unknown_worker_status"}
        except subprocess.TimeoutExpired:
            status = "timeout"
            calls = 0
            payload = {"status": "timeout"}
            violation = None
            worker_rc = None
        except OSError as error:
            status = "error"
            payload = {"error": type(error).__name__}
        duration_ms = int((time.monotonic() - started) * 1000)
        _audit(base, "run", spec["id"], spec["version"], spec_digest(spec),
               result=status, calls=calls, duration_ms=duration_ms, tools=tools,
               max_calls=max_calls, input_kind=input_info.get("kind"),
               input_files=input_info.get("files"), input_bytes=input_info.get("bytes"),
               timeout_ms=int(float(timeout) * 1000), violation=violation,
               worker_rc=worker_rc)
        audit_written = True
    finally:
        cleaned = True
        if sandbox is not None:
            shutil.rmtree(sandbox, ignore_errors=True)
            cleaned = not sandbox.exists()
    return {
        "schema": "herness.cell-run.v1",
        "id": spec["id"],
        "version": spec["version"],
        "status": status,
        "calls": calls,
        "max_calls": max_calls,
        "tools": tools,
        "duration_ms": duration_ms,
        "sandbox_cleaned": cleaned,
        "input": input_info,
        "result": payload,
        "audit": audit_written,
        "limits": "read/list/search по копии входа; write/shell/network запрещены; Python-guard, не OS-изоляция; LLM/UI/сеть/запись вне среза",
    }
