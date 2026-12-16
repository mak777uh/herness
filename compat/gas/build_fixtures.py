"""T-143: генератор GAS-форматных black-box fixtures (наш verifier/gnu.*).

Ephemeral test keys only; private keys не пишутся. Fixtures — тест-векторы, не
сертификация и не обещание совместимости. Схемы повторяют публичные поля pinned
GAS commit без импорта/копирования кода gas-gos-gus.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from .verify import canon, digest, key_id, sha256


def _pub_b64(pub) -> str:
    return base64.b64encode(pub.public_bytes(serialization.Encoding.Raw,
                                             serialization.PublicFormat.Raw)).decode()


def _sign(priv: Ed25519PrivateKey, data: bytes) -> str:
    return base64.b64encode(priv.sign(data)).decode()


def build_gas_fixtures(out_dir: str | Path, metadata: dict[str, Any], *,
                       expired: bool = False) -> dict[str, Any]:
    out = Path(out_dir)
    gas = out / "gas"
    keys = out / "keys"
    gas.mkdir(parents=True, exist_ok=True)
    keys.mkdir(parents=True, exist_ok=True)
    node = Ed25519PrivateKey.generate()
    owner = Ed25519PrivateKey.generate()
    executor = Ed25519PrivateKey.generate()
    (keys / "node.pub").write_text(_pub_b64(node.public_key()) + "\n", encoding="utf-8")
    (keys / "owner.pub").write_text(_pub_b64(owner.public_key()) + "\n", encoding="utf-8")
    (keys / "executor.pub").write_text(_pub_b64(executor.public_key()) + "\n", encoding="utf-8")
    cell = metadata["cell_id"]
    law = metadata["law_stack_digest"]
    policy = metadata["policy_digest"]
    now = "2026-12-16T16:00:00+00:00"
    manifest = {
        "v": 1, "node_id": key_id(node.public_key()), "issued_at": now,
        "alg": {"sig": "ed25519", "hash": "sha256"}, "trust": "self-asserted",
        "cpu": {"arch": "x86_64", "cores": 4}, "mem_mb": 8192, "accel": [],
        "interfaces": ["loopback"], "os": {"kind": "herness-provider-pilot", "version": "0.1.0"},
        "models": [], "env": ["python3.14"], "artifacts": [], "display": {},
        "herness": {"provider": "herness.provider.v1", "cell_id": cell, "cell_kind": "citizen",
                    "law_stack_digest": law, "policy_digest": policy},
    }
    manifest["sig"] = _sign(node, canon(manifest))
    capability = {
        "v": 1, "issuer": key_id(owner.public_key()), "subject": "agent:main",
        "audience": manifest["node_id"], "action": "docs",
        "resource": {"kind": "herness.policy.evaluate", "cell_id": cell,
                     "resource": "archive:citizen", "law_stack_digest": law,
                     "policy_digest": policy},
        "limits": {"max_calls": 1, "max_input_bytes": 4096},
        "not_before": "2026-12-16T15:59:59+00:00",
        "expires_at": "2020-01-01T00:00:00+00:00" if expired else "2035-01-01T00:00:00+00:00",
        "nonce": "herness-gas-compat-" + ("expired" if expired else "001"),
        "parent": None, "alg": {"sig": "ed25519"},
    }
    capability["sig"] = _sign(owner, canon(capability))
    input_text = json.dumps({"cell_id": cell, "action": "read", "resource": "archive:citizen"},
                            ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    output_text = json.dumps({"cell_id": cell, "decision": "allow", "policy_digest": policy},
                             ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    task = {
        "id": "task-herness-compat-001", "kind": "herness.policy.evaluate",
        "payload": input_text, "status": "queued", "created": "2026-12-16T16:05:00+00:00",
        "node_id": None, "subject": "agent:main", "auth_level": "A2", "target_node": None,
        "claimed_by": None, "result": None, "capability_hash": digest(capability),
        "herness": {"cell_id": cell, "law_stack_digest": law, "policy_digest": policy,
                    "note": "GAS task is unsigned in pinned commit"},
    }
    deed = {
        "v": 1, "deed_id": "deed-herness-compat-001",
        "capability_hash": digest(capability),
        "input_hash": sha256(input_text.encode()),
        "runtime_hash": sha256("herness.provider.v1/policy-evaluate".encode()),
        "weights_hash": sha256(b"no-weights"),
        "output_hash": sha256(output_text.encode()),
        "executor": key_id(executor.public_key()),
        "started_at": "2026-12-16T16:06:00+00:00",
        "finished_at": "2026-12-16T16:06:00+00:00",
        "metrics": {"policy_digest": policy, "cell_id": cell}, "prev": None,
        "alg": {"sig": "ed25519"},
        "herness": {"cell_id": cell, "law_stack_digest": law, "policy_digest": policy},
    }
    deed["sig"] = _sign(executor, canon(deed))
    for name, value in (("manifest.json", manifest), ("capability.json", capability),
                        ("task.json", task), ("deed.json", deed)):
        (gas / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (gas / "deed-input.txt").write_text(input_text, encoding="utf-8")
    (gas / "deed-output.txt").write_text(output_text, encoding="utf-8")
    return {
        "dir": str(out), "manifest": str(gas / "manifest.json"),
        "capability": str(gas / "capability.json"), "task": str(gas / "task.json"),
        "deed": str(gas / "deed.json"),
        "public_keys": {"node": str(keys / "node.pub"), "owner": str(keys / "owner.pub"),
                        "executor": str(keys / "executor.pub")},
        "expired": expired,
    }
