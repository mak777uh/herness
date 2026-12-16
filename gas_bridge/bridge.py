"""T-140/D-92 M7/M32: read-only herness <-> GAS/GOS verified bridge P1.

Trust anchor — owner-signed Ed25519 capability (action/resource/limits/TTL/nonce),
not GAS `/auth`, not open `/deed` (signing oracle) and not `/run`. The bridge owns
a separate node key used only to sign manifest/health/artifacts/deeds. It executes
only an approved read-only cell-forge cell in a temp sandbox and returns signed
artifact/deed; no root/UI/state, no external network, no LLM, no write/shell/network.

Reuses herness constraints (T-141 provider crypto, T-142/T-143 GAS coordination,
T-144 VecDHT is not connected). It does not import or copy GAS/GOS code.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from core.cell_forge import CellForgeError, run_cell, spec_digest, validate_cell_spec
from provider.crypto import (
    canonical_bytes,
    key_to_hex,
    load_private_key,
    load_public_key,
    public_key_text,
    sign_object,
    verify_object,
)

BRIDGE_SCHEMA = "herness.gas-bridge.v1"
CAPABILITY_SCHEMA = "herness.gas-bridge-capability.v1"
ARTIFACT_SCHEMA = "herness.gas-bridge-artifact.v1"
DEED_SCHEMA = "herness.gas-bridge-deed.v1"
HEALTH_SCHEMA = "herness.gas-bridge-health.v1"
SURFACE_SCHEMA = "herness.gas-bridge-surface.v1"
ACTION_FORGE = "herness.cell.forge"
ACTIONS = (ACTION_FORGE,)
LEVELS = ("A2", "A3", "A4")
CAP_FIELDS = {
    "schema", "cap_id", "issuer", "subject", "level", "project", "aud",
    "action", "resource", "limits", "iat", "exp", "nonce", "sig",
}
CAP_OPTIONAL = {"law_stack_digest", "policy_digest"}
CAP_LIMIT_FIELDS = {"max_calls", "timeout_s"}
SAFE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9:._>-]{0,120}$")
SAFE_PROJECT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,80}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
SIG_PREFIX = "ed25519:"
MAX_INPUT_FILES = 200
MAX_INPUT_BYTES = 5_000_000
MAX_BODY = 65_536


class BridgeError(ValueError):
    def __init__(self, message: str, code: str = "REFUSED", status: int = 403):
        super().__init__(message)
        self.code = code
        self.status = status


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _sha256_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _digest_obj(value: Any) -> str:
    return _sha256_bytes(canonical_bytes(value))


def capability_hash(capability: dict) -> str:
    """sha256 канонического JSON capability (включая sig)."""
    return _digest_obj(capability)


def derive_node_id(public_key) -> str:
    return public_key_text(public_key)


def _key_to_text(public_key) -> str:
    return "ed25519:" + key_to_hex(public_key)


def _check_digest(value: Any, field: str) -> None:
    if value is not None and (not isinstance(value, str) or not DIGEST_RE.fullmatch(value)):
        raise BridgeError(f"capability: {field} должен быть sha256:<64 hex>", "CAPABILITY_INVALID", 403)


class GasBridge:
    def __init__(
        self,
        *,
        node_private_key,
        owner_public_key,
        project: str,
        cells: list[str] | tuple[str, ...],
        forge_home: str | Path,
        version: str = "0.1.0-p1",
        max_calls: int = 8,
        max_timeout_s: float = 10.0,
        max_ttl_s: float = 3600.0,
        audit_path: str | Path | None = None,
        work_dir: str | Path | None = None,
        now_fn: Callable[[], float] | None = None,
    ):
        if not isinstance(project, str) or not SAFE_PROJECT_RE.fullmatch(project):
            raise BridgeError("project: недопустимый id", "BAD_CONFIG", 500)
        cells = [c for c in dict.fromkeys(cells) if isinstance(c, str) and c]
        if not cells:
            raise BridgeError("cells: нужен хотя бы один разрешённый id", "BAD_CONFIG", 500)
        if any(not SAFE_ID_RE.fullmatch(c) for c in cells):
            raise BridgeError("cells: недопустимый id", "BAD_CONFIG", 500)
        if not isinstance(max_calls, int) or isinstance(max_calls, bool) or not (1 <= max_calls <= 8):
            raise BridgeError("max_calls: 1..8", "BAD_CONFIG", 500)
        if isinstance(max_timeout_s, bool) or not isinstance(max_timeout_s, (int, float)) or not (0 < max_timeout_s <= 60):
            raise BridgeError("max_timeout_s: 0 < t <= 60", "BAD_CONFIG", 500)
        if isinstance(max_ttl_s, bool) or not isinstance(max_ttl_s, (int, float)) or not (0 < max_ttl_s <= 86400):
            raise BridgeError("max_ttl_s: 0 < ttl <= 86400", "BAD_CONFIG", 500)
        self.node_private_key = node_private_key
        self.node_public_key = node_private_key.public_key()
        self.owner_public_key = owner_public_key
        self.owner_pub_hex = key_to_hex(owner_public_key)
        self.node_pub_hex = key_to_hex(self.node_public_key)
        self.node_pub = public_key_text(self.node_public_key)
        self.node_id = derive_node_id(self.node_public_key)
        self.project = project
        self.cells = sorted(cells)
        self.forge_home = Path(forge_home)
        self.version = version
        self.max_calls = max_calls
        self.max_timeout_s = float(max_timeout_s)
        self.max_ttl_s = float(max_ttl_s)
        self.audit_path = Path(audit_path) if audit_path else None
        self.work_dir = Path(work_dir) if work_dir else None
        if self.work_dir is not None:
            self.work_dir.mkdir(parents=True, exist_ok=True)
        self._now = now_fn or time.time
        self._used_nonces: set[str] = set()
        self._artifacts: dict[str, dict] = {}
        self._deeds: dict[str, dict] = {}
        self._tasks: dict[str, dict] = {}
        self._counters = {"tasks_ok": 0, "tasks_refused": 0, "capabilities_rejected": 0}
        self._audit_events: list[dict] = []
        self._audit_prev = "sha256:" + "0" * 64
        self._lock = threading.Lock()
        self._manifest_claims = self._manifest()
        self._manifest = sign_object(self._manifest_claims, self.node_private_key)

    # ---------- public signed metadata ----------

    def _manifest(self) -> dict:
        return {
            "schema": BRIDGE_SCHEMA,
            "name": "herness-gas-bridge",
            "version": self.version,
            "mode": "P1-read-only",
            "node_id": self.node_id,
            "node_pub": self.node_pub,
            "owner_pub": _key_to_text(self.owner_public_key),
            "capability_schema": CAPABILITY_SCHEMA,
            "actions": list(ACTIONS),
            "levels": list(LEVELS),
            "project": self.project,
            "cells": list(self.cells),
            "limits": {
                "max_calls": self.max_calls,
                "max_timeout_s": self.max_timeout_s,
                "max_ttl_s": self.max_ttl_s,
            },
            "surface": [
                "GET /manifest", "GET /health", "GET /node_pub",
                "GET /surface/json", "POST /tasks",
            ],
            "trust": "owner-signed Ed25519 capability (action/resource/limits/TTL/nonce); never /auth; /deed is not used; /run is not used",
            "not_supported": ["/auth", "/deed", "/deed/verify", "/run", "/v1/bridges/open"],
            "not_claimed": [
                "GAS/GOS certification or full compatibility",
                "GUS profile, LLM, local inference, wasm, OS isolation",
                "production/G1, legal validity, external network",
                "herness root/UI-state/active history access",
            ],
            "read_only": True,
            "network": "loopback only; adapter/CLI is owner-started",
        }

    def manifest(self) -> dict:
        return dict(self._manifest)

    def node_pub_document(self) -> dict:
        return {
            "schema": "herness.gas-bridge.node-pub.v1",
            "node_id": self.node_id,
            "node_pub": self.node_pub,
            "owner_pub": _key_to_text(self.owner_public_key),
            "version": self.version,
        }

    def health(self) -> dict:
        claims = {
            "schema": HEALTH_SCHEMA,
            "status": "ok",
            "version": self.version,
            "node_id": self.node_id,
            "node_pub": self.node_pub,
            "read_only": True,
            "no_root_ui_state": True,
            "counters": dict(self._counters),
            "at": _now_iso(),
        }
        return sign_object(claims, self.node_private_key)

    def surface(self) -> dict:
        return {
            "schema": SURFACE_SCHEMA,
            "version": self.version,
            "node_id": self.node_id,
            "project": self.project,
            "cells": list(self.cells),
            "actions": list(ACTIONS),
            "limits": {
                "max_calls": self.max_calls,
                "max_timeout_s": self.max_timeout_s,
                "max_ttl_s": self.max_ttl_s,
            },
            "read_only": True,
            "surface": ["GET /manifest", "GET /health", "GET /node_pub", "GET /surface/json", "POST /tasks"],
            "not_supported": ["/auth", "/deed", "/run"],
        }

    # ---------- capability ----------

    def verify_capability(
        self,
        capability: Any,
        *,
        action: str = ACTION_FORGE,
        cell: str | None = None,
        now: float | None = None,
    ) -> dict:
        if not isinstance(capability, dict):
            raise BridgeError("capability: нужен JSON-объект", "CAPABILITY_REQUIRED", 403)
        keys = set(capability)
        if not (CAP_FIELDS <= keys) or (keys - CAP_FIELDS - CAP_OPTIONAL):
            raise BridgeError("capability: недостающие/неизвестные поля", "CAPABILITY_INVALID", 403)
        if capability.get("schema") != CAPABILITY_SCHEMA:
            raise BridgeError("capability: неверная схема", "CAPABILITY_INVALID", 403)
        if not verify_object(capability, self.owner_public_key):
            raise BridgeError("capability: подпись владельца неверна", "CAPABILITY_SIGNATURE", 403)
        for field in ("cap_id", "subject", "project", "action", "resource", "nonce"):
            value = capability.get(field)
            if not isinstance(value, str) or not SAFE_ID_RE.fullmatch(value):
                raise BridgeError(f"capability: неверное поле {field}", "CAPABILITY_INVALID", 403)
        if capability.get("issuer") != "owner:" + self.owner_pub_hex:
            raise BridgeError("capability: issuer не совпадает с owner", "CAPABILITY_INVALID", 403)
        if capability.get("level") not in LEVELS:
            raise BridgeError("capability: недопустимый уровень (нужен A2+)", "CAPABILITY_LEVEL", 403)
        if capability.get("aud") not in (self.node_id, "herness.gas-bridge.v1"):
            raise BridgeError("capability: audience не для этого моста", "CAPABILITY_AUDIENCE", 403)
        if capability.get("action") != action:
            raise BridgeError("capability: action не совпадает", "CAPABILITY_ACTION", 403)
        if capability.get("project") != self.project:
            raise BridgeError("capability: проект не совпадает (cross-project)", "CROSS_PROJECT", 403)
        resource = capability.get("resource")
        if not isinstance(resource, str) or not resource.startswith("cell:"):
            raise BridgeError("capability: resource должен быть cell:<id>", "CAPABILITY_SCOPE", 403)
        res_cell = resource[len("cell:"):]
        if res_cell not in self.cells:
            raise BridgeError(f"capability: cell {res_cell} не разрешена этому мосту", "CELL_NOT_ALLOWED", 403)
        if cell is not None and res_cell != cell:
            raise BridgeError("capability: resource не совпадает с запрошенной cell", "CAPABILITY_SCOPE", 403)
        limits = capability.get("limits")
        if not isinstance(limits, dict) or set(limits) != CAP_LIMIT_FIELDS:
            raise BridgeError("capability: limits должны содержать max_calls/timeout_s", "CAPABILITY_LIMITS", 403)
        max_calls = limits.get("max_calls")
        timeout = limits.get("timeout_s")
        if isinstance(max_calls, bool) or not isinstance(max_calls, int) or not (1 <= max_calls <= self.max_calls):
            raise BridgeError("capability: max_calls вне лимита моста", "CAPABILITY_LIMITS", 403)
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not (0 < timeout <= self.max_timeout_s):
            raise BridgeError("capability: timeout_s вне лимита моста", "CAPABILITY_LIMITS", 403)
        iat, exp = capability.get("iat"), capability.get("exp")
        if isinstance(iat, bool) or isinstance(exp, bool) or not isinstance(iat, (int, float)) or not isinstance(exp, (int, float)):
            raise BridgeError("capability: iat/exp должны быть числами", "CAPABILITY_INVALID", 403)
        now_ts = self._now() if now is None else float(now)
        if exp <= now_ts:
            raise BridgeError("capability: срок истёк", "CAPABILITY_EXPIRED", 403)
        if iat > now_ts + 60:
            raise BridgeError("capability: iat из будущего", "CAPABILITY_INVALID", 403)
        if exp <= iat:
            raise BridgeError("capability: exp <= iat", "CAPABILITY_INVALID", 403)
        if exp - iat > self.max_ttl_s + 1e-6:
            raise BridgeError("capability: TTL больше лимита моста", "CAPABILITY_TTL", 403)
        _check_digest(capability.get("law_stack_digest"), "law_stack_digest")
        _check_digest(capability.get("policy_digest"), "policy_digest")
        if capability["nonce"] in self._used_nonces:
            raise BridgeError("capability: nonce уже использован (replay)", "CAPABILITY_REPLAY", 403)
        return capability

    # ---------- cell forge ----------

    def _load_spec(self, cell: str) -> dict:
        if cell not in self.cells:
            raise BridgeError(f"cell {cell} не разрешена", "CELL_NOT_ALLOWED", 403)
        path = self.forge_home / "data" / "cell-forge" / "approved" / f"{cell}.json"
        try:
            spec = json.loads(path.read_text(encoding="utf-8"))
            validate_cell_spec(spec)
        except (OSError, ValueError) as error:
            raise BridgeError(f"cell-forge: одобренный манифест {cell} недоступен/невалиден", "CELL_NOT_APPROVED", 403) from error
        if spec.get("id") != cell:
            raise BridgeError("cell-forge: id манифеста не совпадает", "CELL_NOT_APPROVED", 403)
        return spec

    def _input_digest(self, input_path: str | Path) -> str:
        path = Path(input_path)
        if not path.exists():
            raise BridgeError("input: путь не найден", "INPUT_INVALID", 400)
        files: list[tuple[str, Path]] = []
        if path.is_file():
            files = [(path.name, path)]
        elif path.is_dir():
            for root, dirs, names in os.walk(path, followlinks=False):
                dirs.sort()
                for name in sorted(names):
                    p = Path(root) / name
                    if p.is_symlink() or not p.is_file():
                        continue
                    rel = p.relative_to(path).as_posix()
                    files.append((rel, p))
                    if len(files) > MAX_INPUT_FILES:
                        raise BridgeError("input: больше 200 файлов", "INPUT_INVALID", 400)
        else:
            raise BridgeError("input: нужен файл или каталог", "INPUT_INVALID", 400)
        total = 0
        rows = []
        for rel, p in files:
            data = p.read_bytes()
            total += len(data)
            if total > MAX_INPUT_BYTES:
                raise BridgeError("input: больше 5 МБ", "INPUT_INVALID", 400)
            rows.append({"path": rel, "bytes": len(data), "sha256": _sha256_bytes(data)})
        return _digest_obj(rows)

    def execute(self, body: Any, *, now: float | None = None) -> dict:
        if not isinstance(body, dict):
            raise BridgeError("тело задачи: нужен JSON-объект", "BAD_REQUEST", 400)
        if "capability" not in body:
            raise BridgeError("нужен owner-signed capability (не /auth, не Bearer)", "CAPABILITY_REQUIRED", 403)
        allowed = {"capability", "cell", "input", "query"}
        if set(body) - allowed:
            raise BridgeError("тело задачи: неизвестные поля", "BAD_REQUEST", 400)
        for field in ("cell", "input"):
            if field not in body:
                raise BridgeError(f"тело задачи: нет поля {field}", "BAD_REQUEST", 400)
        cell = body.get("cell")
        if not isinstance(cell, str) or not SAFE_ID_RE.fullmatch(cell):
            raise BridgeError("cell: недопустимый id", "BAD_REQUEST", 400)
        query = body.get("query", "")
        if not isinstance(query, str) or len(query) > 200:
            raise BridgeError("query: строка до 200 символов", "BAD_REQUEST", 400)
        input_path = body.get("input")
        if not isinstance(input_path, (str, os.PathLike)):
            raise BridgeError("input: нужен путь", "BAD_REQUEST", 400)
        with self._lock:
            try:
                cap = self.verify_capability(
                    body.get("capability"), action=ACTION_FORGE, cell=cell, now=now
                )
                spec = self._load_spec(cell)
                input_digest = self._input_digest(input_path)
                if cap["nonce"] in self._used_nonces:
                    raise BridgeError("capability: nonce уже использован (replay)", "CAPABILITY_REPLAY", 403)
                self._used_nonces.add(cap["nonce"])
            except BridgeError:
                self._counters["capabilities_rejected"] += 1
                self._audit("task", "", "REFUSED", cap_id="", cell=cell, code="refused")
                raise
            max_calls = min(int(spec["budget"]["max_calls"]), int(cap["limits"]["max_calls"]))
            timeout = min(float(cap["limits"]["timeout_s"]), self.max_timeout_s)
            temp_home = Path(tempfile.mkdtemp(prefix="herness-gas-bridge-", dir=str(self.work_dir) if self.work_dir else None))
            try:
                approved = temp_home / "data" / "cell-forge" / "approved"
                approved.mkdir(parents=True, exist_ok=True)
                temp_spec = copy.deepcopy(spec)
                temp_spec["budget"]["max_calls"] = max_calls
                (approved / f"{cell}.json").write_text(
                    json.dumps(temp_spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                )
                try:
                    run = run_cell(
                        temp_home, cell, input_path, query=query, timeout=timeout,
                        temp_parent=temp_home,
                    )
                except CellForgeError as error:
                    self._audit("task", "", "REFUSED", cap_id=cap["cap_id"], cell=cell, code="cell_refused")
                    raise BridgeError(f"cell-forge отказал: {error}", "CELL_REFUSED", 403) from error
            finally:
                # temp home is bridge-owned; never source forge_home/root/UI.
                import shutil
                shutil.rmtree(temp_home, ignore_errors=True)
            if run.get("status") != "ok":
                self._counters["tasks_refused"] += 1
                self._audit("task", "", "REFUSED", cap_id=cap["cap_id"], cell=cell, code=f"cell_{run.get('status')}")
                raise BridgeError(f"cell-forge статус {run.get('status')} — задача не принята", "CELL_STATUS", 403)
            cap_hash = capability_hash(cap)
            task_id = "gtask-" + _digest_obj({
                "capability_hash": cap_hash, "cell": cell, "nonce": cap["nonce"],
                "input_digest": input_digest,
            })[len("sha256:"):][:24]
            payload = {
                "schema": "herness.gas-bridge.cell-result.v1",
                "cell": cell,
                "run": run,
                "input_digest": input_digest,
            }
            payload_bytes = canonical_bytes(payload)
            artifact_claims = {
                "schema": ARTIFACT_SCHEMA,
                "digest": _sha256_bytes(payload_bytes),
                "media_type": "application/json",
                "bytes": len(payload_bytes),
                "payload": payload,
                "producer": self.node_id,
                "producer_pub": self.node_pub,
                "created_at": _now_iso(),
            }
            artifact = sign_object(artifact_claims, self.node_private_key)
            deed_claims = {
                "schema": DEED_SCHEMA,
                "deed_id": "gdeed-" + _digest_obj({
                    "task_id": task_id, "capability_hash": cap_hash,
                    "artifact_digest": artifact["digest"],
                })[len("sha256:"):][:24],
                "task_id": task_id,
                "capability_hash": cap_hash,
                "capability_id": cap["cap_id"],
                "subject": cap["subject"],
                "level": cap["level"],
                "project": cap["project"],
                "action": cap["action"],
                "resource": cap["resource"],
                "cell": cell,
                "cell_spec_digest": spec_digest(spec),
                "input_digest": input_digest,
                "output_digest": artifact["digest"],
                "artifact_digest": artifact["digest"],
                "verdict": "PASS",
                "metrics": {
                    "calls": run.get("calls", 0),
                    "max_calls": run.get("max_calls", max_calls),
                    "duration_ms": run.get("duration_ms", 0),
                    "timeout_s": timeout,
                },
                "runtime": {
                    "bridge": self.version,
                    "cell_id": cell,
                    "cell_version": spec.get("version"),
                    "sandbox": "read-only cell-forge (Python audit-hook; not OS isolation)",
                },
                "executor": self.node_id,
                "executor_pub": self.node_pub,
                "created_at": _now_iso(),
            }
            for field in ("law_stack_digest", "policy_digest"):
                if field in cap:
                    deed_claims[field] = cap[field]
            deed = sign_object(deed_claims, self.node_private_key)
            result = {
                "schema": "herness.gas-bridge.task-result.v1",
                "task_id": task_id,
                "status": "completed",
                "verdict": "PASS",
                "artifact": artifact,
                "deed": deed,
            }
            self._tasks[task_id] = result
            self._artifacts[artifact["digest"]] = artifact
            self._deeds[deed["deed_id"]] = deed
            self._counters["tasks_ok"] += 1
            self._audit("task", task_id, "OK", cap_id=cap["cap_id"], cell=cell,
                        code="ok", calls=run.get("calls", 0))
            return result

    # ---------- audit (no bodies/secrets) ----------

    def _audit(self, action: str, task_id: str, result: str, *, cap_id: str = "",
               cell: str = "", code: str = "", calls: int = 0) -> None:
        entry = {
            "at": _now_iso(),
            "action": action,
            "task_id": task_id,
            "cap_id": cap_id,
            "cell": cell,
            "result": result,
            "code": code,
            "calls": calls,
            "prev": self._audit_prev,
        }
        entry["hash"] = _digest_obj(entry)
        self._audit_prev = entry["hash"]
        self._audit_events.append(entry)
        if self.audit_path is not None:
            self.audit_path.parent.mkdir(parents=True, exist_ok=True)
            with self.audit_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, ensure_ascii=False, separators=(",", ":")) + "\n")

    def audit_events(self) -> list[dict]:
        return list(self._audit_events)


# ---------- independent verifiers (with any node pubkey) ----------

def verify_artifact(artifact: Any, node_public_key) -> bool:
    try:
        if not isinstance(artifact, dict) or artifact.get("schema") != ARTIFACT_SCHEMA:
            return False
        expected_id = derive_node_id(node_public_key)
        if artifact.get("producer") != expected_id:
            return False
        if artifact.get("producer_pub") != public_key_text(node_public_key):
            return False
        if not verify_object(artifact, node_public_key):
            return False
        payload = artifact.get("payload")
        raw = canonical_bytes(payload)
        if artifact.get("digest") != _sha256_bytes(raw):
            return False
        if artifact.get("bytes") != len(raw):
            return False
        return True
    except Exception:
        return False


def verify_deed(deed: Any, node_public_key, artifact: Any | None = None) -> bool:
    try:
        if not isinstance(deed, dict) or deed.get("schema") != DEED_SCHEMA:
            return False
        expected_id = derive_node_id(node_public_key)
        if deed.get("executor") != expected_id:
            return False
        if deed.get("executor_pub") != public_key_text(node_public_key):
            return False
        if not verify_object(deed, node_public_key):
            return False
        if not isinstance(deed.get("output_digest"), str) or not DIGEST_RE.fullmatch(deed["output_digest"]):
            return False
        if deed.get("artifact_digest") != deed.get("output_digest"):
            return False
        if not isinstance(deed.get("capability_hash"), str) or not DIGEST_RE.fullmatch(deed["capability_hash"]):
            return False
        for field in ("law_stack_digest", "policy_digest"):
            if field in deed and (not isinstance(deed[field], str) or not DIGEST_RE.fullmatch(deed[field])):
                return False
        if deed.get("verdict") != "PASS":
            return False
        if artifact is not None:
            if not verify_artifact(artifact, node_public_key):
                return False
            if artifact.get("digest") != deed.get("output_digest"):
                return False
        return True
    except Exception:
        return False


def load_bridge_keys(owner_pub_path: str | Path, node_key_path: str | Path):
    """Загрузить owner pub и node private key (seed не логируется/не возвращается)."""
    owner_pub = load_public_key(Path(owner_pub_path).read_text(encoding="utf-8"))
    node_key = load_private_key(Path(node_key_path).read_text(encoding="utf-8"))
    return owner_pub, node_key
