"""T-140 P1 static test vectors generator (ephemeral keys; public keys only).

Run from repo root with cryptography available:
    python compat/gas/bridge/build_vectors.py
Never stores private keys; artifact/deed are from a real temp read-only cell-forge run.
"""
from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from gas_bridge.bridge import ACTION_FORGE, CAPABILITY_SCHEMA, GasBridge
from provider.crypto import key_to_hex, public_key_text, sign_object

OUT = Path(__file__).resolve().parent
LAW_DIGEST = "sha256:ede3762d296a43a6052372b23e4114b5f1626daf6f4db8008112d901c37bb6ca"
POLICY_DIGEST = "sha256:252c15b6e5fe1dc72e9510b210acf2861dce1b6774a796ebeb6ef7cfdd6957f7"


def main() -> int:
    owner = Ed25519PrivateKey.generate()
    node = Ed25519PrivateKey.generate()
    owner_pub = owner.public_key()
    node_pub = node.public_key()
    now = time.time()
    td = Path(tempfile.mkdtemp(prefix="herness-gas-bridge-vectors-"))
    forge = td / "forge-home"
    approved = forge / "data" / "cell-forge" / "approved"
    approved.mkdir(parents=True)
    spec = {
        "schema": "herness.cell-spec.v1",
        "id": "cell-read",
        "name": "Read-only bridge probe",
        "version": "1.0.0",
        "description": "T-140 read-only cell forge",
        "prompt": "Прочитай вход и дай краткую сводку.",
        "capabilities": {"tools": ["list", "read"], "write": False, "shell": False, "network": False},
        "budget": {"max_calls": 4},
    }
    (approved / "cell-read.json").write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    inp = td / "input"
    inp.mkdir()
    (inp / "a.txt").write_text("alpha\n", encoding="utf-8")
    (inp / "b.txt").write_text("beta\n", encoding="utf-8")
    bridge = GasBridge(
        node_private_key=node,
        owner_public_key=owner_pub,
        project="project-alpha",
        cells=["cell-read"],
        forge_home=forge,
        audit_path=td / "audit.jsonl",
        work_dir=td / "work",
        now_fn=lambda: now,
    )
    cap = sign_object({
        "schema": CAPABILITY_SCHEMA,
        "cap_id": "cap-vector-1",
        "issuer": "owner:" + key_to_hex(owner_pub),
        "subject": "agent:main",
        "level": "A2",
        "project": "project-alpha",
        "aud": bridge.node_id,
        "action": ACTION_FORGE,
        "resource": "cell:cell-read",
        "limits": {"max_calls": 4, "timeout_s": 5},
        "iat": now - 10,
        "exp": now + 300,
        "nonce": "nonce-vector-1",
        "law_stack_digest": LAW_DIGEST,
        "policy_digest": POLICY_DIGEST,
    }, owner)
    result = bridge.execute({"capability": cap, "cell": "cell-read", "input": str(inp), "query": "alpha"})
    keys = OUT / "keys"
    keys.mkdir(parents=True, exist_ok=True)
    (keys / "owner.pub").write_text("ed25519:" + key_to_hex(owner_pub) + "\n", encoding="utf-8")
    (keys / "node.pub").write_text("ed25519:" + key_to_hex(node_pub) + "\n", encoding="utf-8")
    for name, doc in [
        ("manifest.json", bridge.manifest()),
        ("health.json", bridge.health()),
        ("node_pub.json", bridge.node_pub_document()),
        ("capability.json", cap),
        ("artifact.json", result["artifact"]),
        ("deed.json", result["deed"]),
    ]:
        (OUT / name).write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    meta = {
        "schema": "herness.gas-bridge-p1-vectors.v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)),
        "note": "public keys only; private keys were ephemeral and discarded; capability TTL is short (signature/format vector); full flow — tests/gas_bridge_cases.py",
        "node_id": bridge.node_id,
        "owner_pub": public_key_text(owner_pub),
        "node_pub": public_key_text(node_pub),
        "law_stack_digest": LAW_DIGEST,
        "policy_digest": POLICY_DIGEST,
        "files": ["manifest.json", "health.json", "node_pub.json", "capability.json", "artifact.json", "deed.json"],
    }
    (OUT / "vectors.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"T-140 vectors written to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
