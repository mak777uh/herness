"""Ed25519 + канонический JSON для herness.provider.v1.

Используется только проверенная библиотека `cryptography` (Ed25519). Свой ASM/C
крипто не пишется (T-137). Приватный ключ провайдера читается из файла только
на старте, не логируется и не возвращается в API. Capability подписывает
владелец; провайдер только проверяет подпись публичным ключом владельца.
"""
from __future__ import annotations

import json
import re
import time
from typing import Any

from .errors import ProviderError

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey,
        Ed25519PublicKey,
    )
except Exception as exc:  # pragma: no cover - окружение без cryptography
    raise ImportError("herness.provider.v1 требует cryptography (Ed25519)") from exc

CAP_SCHEMA = "herness.capability.v1"
CAP_FIELDS = (
    "schema", "cap_id", "issuer", "subject", "cell_id", "aud", "action",
    "resource", "law_stack_digest", "iat", "exp", "nonce", "sig",
)
DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
SAFE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9:._>-]{0,120}$")
SIG_PREFIX = "ed25519:"


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def _strip_prefix(text: str, prefix: str = SIG_PREFIX) -> str:
    if not isinstance(text, str):
        raise ProviderError("ожидается строка ключа/подписи", "BAD_KEY", 400)
    value = text.strip()
    if value.startswith(prefix):
        value = value[len(prefix):]
    return value


def key_to_hex(key: Ed25519PrivateKey | Ed25519PublicKey) -> str:
    from cryptography.hazmat.primitives import serialization
    if isinstance(key, Ed25519PrivateKey):
        raw = key.private_bytes(
            serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
            serialization.NoEncryption())
    else:
        raw = key.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return raw.hex()


def public_key_text(key: Ed25519PublicKey) -> str:
    return "ed25519:" + key_to_hex(key)


def load_private_key(text: str) -> Ed25519PrivateKey:
    value = _strip_prefix(text, SIG_PREFIX)
    if not HEX64_RE.fullmatch(value):
        raise ProviderError("private key: ожидается 32-байтный hex seed", "BAD_KEY", 400)
    return Ed25519PrivateKey.from_private_bytes(bytes.fromhex(value))


def load_public_key(text: str) -> Ed25519PublicKey:
    value = _strip_prefix(text, SIG_PREFIX)
    if not HEX64_RE.fullmatch(value):
        raise ProviderError("public key: ожидается 32-байтный hex", "BAD_KEY", 400)
    return Ed25519PublicKey.from_public_bytes(bytes.fromhex(value))


def sign_object(obj: dict, private_key: Ed25519PrivateKey) -> dict:
    claims = {k: v for k, v in obj.items() if k != "sig"}
    sig = private_key.sign(canonical_bytes(claims))
    out = dict(claims)
    out["sig"] = SIG_PREFIX + sig.hex()
    return out


def verify_object(obj: dict, public_key: Ed25519PublicKey) -> bool:
    if not isinstance(obj, dict) or not isinstance(obj.get("sig"), str):
        return False
    sig = obj.get("sig", "")
    if not sig.startswith(SIG_PREFIX):
        return False
    try:
        raw_sig = bytes.fromhex(sig[len(SIG_PREFIX):])
    except ValueError:
        return False
    if len(raw_sig) != 64:
        return False
    claims = {k: v for k, v in obj.items() if k != "sig"}
    try:
        public_key.verify(raw_sig, canonical_bytes(claims))
        return True
    except Exception:
        return False


def sign_capability(capability: dict, owner_private_key: Ed25519PrivateKey) -> dict:
    """Owner-подпись capability; в тестах/церемонии владельца. Провайдер это не вызывает."""
    return sign_object(capability, owner_private_key)


def verify_capability(capability: Any, owner_public_key: Ed25519PublicKey, *,
                      owner_pub_hex: str, node_id: str, action: str, cell_id: str,
                      resource: str, law_stack_digest: str,
                      now: float | None = None) -> dict:
    if not isinstance(capability, dict):
        raise ProviderError("capability: нужен JSON-объект", "CAPABILITY_INVALID", 403)
    if set(capability) != set(CAP_FIELDS):
        raise ProviderError("capability: неизвестные/недостающие поля", "CAPABILITY_INVALID", 403)
    if capability.get("schema") != CAP_SCHEMA:
        raise ProviderError("capability: неверная схема", "CAPABILITY_INVALID", 403)
    if not verify_object(capability, owner_public_key):
        raise ProviderError("capability: подпись владельца неверна", "CAPABILITY_INVALID", 403)
    for field in ("cap_id", "subject", "cell_id", "action", "resource", "nonce"):
        if not isinstance(capability.get(field), str) or not SAFE_ID_RE.fullmatch(capability[field]):
            raise ProviderError(f"capability: неверное поле {field}", "CAPABILITY_INVALID", 403)
    if capability.get("issuer") != "owner:" + owner_pub_hex:
        raise ProviderError("capability: issuer не совпадает с owner", "CAPABILITY_INVALID", 403)
    if capability.get("aud") not in (node_id, "herness.provider.v1"):
        raise ProviderError("capability: audience не для этого провайдера", "CAPABILITY_AUDIENCE", 403)
    if capability.get("action") != action:
        raise ProviderError("capability: action не совпадает", "CAPABILITY_ACTION", 403)
    if capability.get("cell_id") != cell_id:
        raise ProviderError("capability: cell не совпадает", "CAPABILITY_SCOPE", 403)
    if capability.get("resource") != resource:
        raise ProviderError("capability: resource не совпадает", "CAPABILITY_SCOPE", 403)
    if capability.get("law_stack_digest") != law_stack_digest:
        raise ProviderError("capability: law_stack_digest не совпадает", "LAW_DIGEST_MISMATCH", 403)
    now_ts = time.time() if now is None else float(now)
    iat, exp = capability.get("iat"), capability.get("exp")
    if not isinstance(iat, (int, float)) or not isinstance(exp, (int, float)):
        raise ProviderError("capability: iat/exp должны быть числами", "CAPABILITY_INVALID", 403)
    if exp <= now_ts:
        raise ProviderError("capability: срок истёк", "CAPABILITY_EXPIRED", 403)
    if iat > now_ts + 60:
        raise ProviderError("capability: iat из будущего", "CAPABILITY_INVALID", 403)
    return capability
