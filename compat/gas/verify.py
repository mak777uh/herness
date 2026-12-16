"""T-143: независимый black-box verifier GAS-совместимых fixtures.

Реализует публичные поля/правила GAS/GOS из pinned commit (manifest/capability/
deed/task) БЕЗ импорта/копирования кода gas-gos-gus. Это наш verifier для
двусторонней проверки с `gnu.*`; он не является сертификацией и не заменяет
их verifier. Task в pinned GAS не имеет криптографического verify — здесь только
структурная проверка + опциональная связка capability_hash; см. COMPATIBILITY-GAS.
"""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import json
from typing import Any, Optional

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

ALG = "ed25519"
MANIFEST_TRUST = ("self-asserted", "hardware-attested")
ALLOWED_ACTIONS = ("infer", "summarize", "ocr", "transcribe", "docs", "reflex")
TASK_FIELDS = ("id", "kind", "payload", "status", "created", "node_id", "subject",
               "auth_level", "target_node", "claimed_by", "result")


def canon(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest(obj: Any) -> str:
    return sha256(canon(obj))


def load_public_b64(text: str) -> Ed25519PublicKey:
    return Ed25519PublicKey.from_public_bytes(base64.b64decode(text.strip()))


def key_id(pub: Ed25519PublicKey) -> str:
    from cryptography.hazmat.primitives import serialization
    raw = pub.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return f"ed25519:{sha256(raw)[:16]}"


def verify_sig(pub: Ed25519PublicKey, sig_b64: str, data: bytes) -> bool:
    try:
        pub.verify(base64.b64decode(sig_b64), data)
        return True
    except Exception:
        return False


def _parse(ts: str) -> dt.datetime:
    return dt.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))


def verify_manifest(manifest: Any, pub: Ed25519PublicKey) -> dict:
    if not isinstance(manifest, dict):
        return {"ok": False, "reason": "bad_shape"}
    body = {k: v for k, v in manifest.items() if k != "sig"}
    if body.get("v") != 1 or (body.get("alg") or {}).get("sig") != ALG:
        return {"ok": False, "reason": "bad_version_or_alg"}
    if body.get("trust") not in MANIFEST_TRUST:
        return {"ok": False, "reason": "bad_trust"}
    if not verify_sig(pub, str(manifest.get("sig", "")), canon(body)):
        return {"ok": False, "reason": "bad_signature"}
    # node_id сверяется отдельно как предупреждение: gnu.verify его не проверяет.
    node_ok = body.get("node_id") == key_id(pub)
    return {"ok": True, "reason": "ok", "node_id_matches_key": node_ok}


def _limits_ok(child: dict, parent: dict) -> bool:
    for k, v in child.items():
        if k not in parent:
            continue
        pv = parent[k]
        if isinstance(v, (int, float)) and isinstance(pv, (int, float)) and v > pv:
            return False
        if isinstance(v, str) and isinstance(pv, str) and v != pv:
            return False
    return True


def verify_capability(cap: Any, pub: Ed25519PublicKey, *, now: Optional[dt.datetime] = None,
                      audience: Optional[str] = None, parent: Optional[dict] = None,
                      seen_nonces: Optional[set[str]] = None,
                      check_action: bool = False) -> dict:
    if not isinstance(cap, dict):
        return {"ok": False, "reason": "bad_shape"}
    now = now or dt.datetime.now(dt.timezone.utc)
    body = {k: v for k, v in cap.items() if k != "sig"}
    if body.get("v") != 1 or (body.get("alg") or {}).get("sig") != ALG:
        return {"ok": False, "reason": "bad_version_or_alg"}
    if body.get("issuer") != key_id(pub):
        return {"ok": False, "reason": "issuer_mismatch"}
    if not verify_sig(pub, str(cap.get("sig", "")), canon(body)):
        return {"ok": False, "reason": "bad_signature"}
    if check_action and body.get("action") not in ALLOWED_ACTIONS:
        return {"ok": False, "reason": "action_not_allowed"}
    try:
        nb = _parse(body["not_before"])
        exp = _parse(body["expires_at"])
    except Exception:
        return {"ok": False, "reason": "bad_time"}
    if now < nb:
        return {"ok": False, "reason": "not_yet_valid"}
    if now > exp:
        return {"ok": False, "reason": "expired"}
    if audience and body.get("audience") != audience:
        return {"ok": False, "reason": "wrong_audience"}
    if seen_nonces is not None and body.get("nonce") in seen_nonces:
        return {"ok": False, "reason": "replay"}
    if parent is not None:
        if body.get("parent") != digest(parent):
            return {"ok": False, "reason": "parent_mismatch"}
        if not _limits_ok(body.get("limits", {}), parent.get("limits", {})):
            return {"ok": False, "reason": "wider_than_parent"}
    return {"ok": True, "reason": "ok"}


def verify_deed(deed: Any, pub: Ed25519PublicKey, *, capability: Optional[dict] = None,
                input_text: Optional[str] = None, output_text: Optional[str] = None) -> dict:
    if not isinstance(deed, dict):
        return {"ok": False, "reason": "bad_shape"}
    body = {k: v for k, v in deed.items() if k != "sig"}
    if body.get("v") != 1 or (body.get("alg") or {}).get("sig") != ALG:
        return {"ok": False, "reason": "bad_version_or_alg"}
    if not verify_sig(pub, str(deed.get("sig", "")), canon(body)):
        return {"ok": False, "reason": "bad_signature"}
    if body.get("executor") != key_id(pub):
        return {"ok": False, "reason": "executor_mismatch"}
    if capability is not None and body.get("capability_hash") != digest(capability):
        return {"ok": False, "reason": "capability_mismatch"}
    if input_text is not None and body.get("input_hash") != sha256(input_text.encode()):
        return {"ok": False, "reason": "input_mismatch"}
    if output_text is not None and body.get("output_hash") != sha256(output_text.encode()):
        return {"ok": False, "reason": "output_mismatch"}
    return {"ok": True, "reason": "ok"}


def verify_task(task: Any, capability: Optional[dict] = None) -> dict:
    """Структурная проверка task (в GAS pinned task не имеет verify)."""
    if not isinstance(task, dict):
        return {"ok": False, "reason": "bad_shape"}
    missing = [field for field in TASK_FIELDS if field not in task]
    if missing:
        return {"ok": False, "reason": "missing_fields:" + ",".join(missing)}
    if not isinstance(task.get("id"), str) or not task.get("id"):
        return {"ok": False, "reason": "bad_id"}
    if not isinstance(task.get("kind"), str) or not task.get("kind"):
        return {"ok": False, "reason": "bad_kind"}
    if task.get("status") not in ("queued", "claimed", "running", "done", "failed", "cancelled"):
        return {"ok": False, "reason": "bad_status"}
    if capability is not None and task.get("capability_hash") is not None:
        if task.get("capability_hash") != digest(capability):
            return {"ok": False, "reason": "capability_mismatch"}
    return {"ok": True, "reason": "ok", "signed": False,
            "note": "pinned gnu.nodes task is unsigned and has no verifier"}
