"""D-83/task-59 slice: owner-auth primitive (PBKDF2-HMAC-SHA256).

Пароль владельца не хранится: только salt и PBKDF2-хеш в `ui-home/data/owner-auth.json`.
Это локальный примитив подтверждения владельца на хосте (вне root/комнаты), не
аппаратная/биометрическая авторизация и не защита от вредоносного процесса,
работающего под тем же пользователем Windows. Destructive restore/rollback ещё
не реализованы; здесь только setup/verify/status.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path

OWNER_AUTH_SCHEMA = "herness.owner-auth.v1"
KDF = "pbkdf2-sha256"
ITERATIONS = 200_000
MIN_PASSPHRASE = 12
MAX_PASSPHRASE = 1024


class OwnerAuthError(ValueError):
    pass


def owner_auth_path(ui_home: str | Path) -> Path:
    return Path(ui_home) / "data" / "owner-auth.json"


def _check_passphrase(passphrase: str) -> None:
    if not isinstance(passphrase, str) or len(passphrase) < MIN_PASSPHRASE:
        raise OwnerAuthError(f"passphrase: минимум {MIN_PASSPHRASE} символов")
    if len(passphrase) > MAX_PASSPHRASE:
        raise OwnerAuthError(f"passphrase: максимум {MAX_PASSPHRASE} символов")


def _derive(passphrase: str, salt: bytes, iterations: int) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", passphrase.encode("utf-8"), salt, iterations, dklen=32)


def setup_owner_auth(ui_home: str | Path, passphrase: str, force: bool = False) -> Path:
    _check_passphrase(passphrase)
    if not ui_home:
        raise OwnerAuthError("нужен ui-home")
    path = owner_auth_path(ui_home)
    if path.exists() and not force:
        raise OwnerAuthError("owner-auth уже настроен; для замены нужен --force")
    salt = secrets.token_bytes(16)
    digest = _derive(passphrase, salt, ITERATIONS)
    payload = {
        "schema": OWNER_AUTH_SCHEMA,
        "kdf": KDF,
        "iterations": ITERATIONS,
        "salt": salt.hex(),
        "hash": digest.hex(),
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, path)
    return path


def _load(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("schema") != OWNER_AUTH_SCHEMA:
        return None
    if data.get("kdf") != KDF:
        return None
    iterations = data.get("iterations")
    if not isinstance(iterations, int) or not (10_000 <= iterations <= 2_000_000):
        return None
    for field in ("salt", "hash"):
        value = data.get(field)
        if not isinstance(value, str):
            return None
        try:
            bytes.fromhex(value)
        except ValueError:
            return None
    return data


def verify_owner_auth(ui_home: str | Path, passphrase: str) -> bool:
    if not isinstance(passphrase, str) or len(passphrase) < MIN_PASSPHRASE:
        return False
    data = _load(owner_auth_path(ui_home))
    if not data:
        return False
    try:
        salt = bytes.fromhex(data["salt"])
        expected = bytes.fromhex(data["hash"])
    except ValueError:
        return False
    actual = _derive(passphrase, salt, int(data["iterations"]))
    return hmac.compare_digest(actual, expected)


def owner_auth_status(ui_home: str | Path) -> dict:
    path = owner_auth_path(ui_home)
    data = _load(path)
    if not data:
        return {"configured": False, "path": str(path)}
    return {
        "configured": True,
        "path": str(path),
        "kdf": data.get("kdf"),
        "iterations": data.get("iterations"),
        "created_at": data.get("created_at"),
        "schema": data.get("schema"),
    }
