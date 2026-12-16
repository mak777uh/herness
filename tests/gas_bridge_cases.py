"""T-140: herness-gas-bridge P1 — owner-signed capability, read-only cell forge,
signed manifest/health/artifact/deed, negative controls. Temp/loopback only.
"""
from __future__ import annotations

import http.client
import json
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
except Exception as exc:  # pragma: no cover - CI без cryptography
    print(f"T-140: SKIP (нет cryptography: {type(exc).__name__}; нужен Ed25519)")
    raise SystemExit(0)

from gas_bridge.bridge import (  # noqa: E402
    ACTION_FORGE,
    ARTIFACT_SCHEMA,
    BRIDGE_SCHEMA,
    CAPABILITY_SCHEMA,
    DEED_SCHEMA,
    GasBridge,
    capability_hash,
    verify_artifact,
    verify_deed,
)
from gas_bridge.server import create_bridge_server  # noqa: E402
from provider.crypto import key_to_hex, load_public_key, public_key_text, sign_object, verify_object  # noqa: E402

CHECKS: list[tuple[str, bool, str]] = []


def check(name: str, condition: bool, detail: object = "") -> None:
    CHECKS.append((name, bool(condition), "" if condition else str(detail)[:300]))


def _spec(cell_id: str, tools: list[str], max_calls: int = 4) -> dict:
    return {
        "schema": "herness.cell-spec.v1",
        "id": cell_id,
        "name": "Read-only bridge probe",
        "version": "1.0.0",
        "description": "T-140 read-only cell forge",
        "prompt": "Прочитай вход и дай краткую сводку.",
        "capabilities": {"tools": tools, "write": False, "shell": False, "network": False},
        "budget": {"max_calls": max_calls},
    }


def _http(port: int, method: str, path: str, body: object | None = None, headers: dict | None = None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    try:
        raw = None
        hdrs = dict(headers or {})
        if body is not None:
            raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
            hdrs["Content-Type"] = "application/json"
        conn.request(method, path, body=raw, headers=hdrs)
        resp = conn.getresponse()
        data = resp.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(data) if data else {}
        except ValueError:
            parsed = {"_raw": data}
        return resp.status, parsed
    finally:
        conn.close()


def main() -> int:
    owner_priv = Ed25519PrivateKey.generate()
    node_priv = Ed25519PrivateKey.generate()
    owner_pub = owner_priv.public_key()
    node_pub = node_priv.public_key()
    owner_hex = key_to_hex(owner_pub)
    node_pub_text = public_key_text(node_pub)
    now = [time.time()]

    td = Path(tempfile.mkdtemp(prefix="herness-gas-bridge-test-"))
    forge_home = td / "forge-home"
    approved = forge_home / "data" / "cell-forge" / "approved"
    approved.mkdir(parents=True, exist_ok=True)
    spec_read = _spec("cell-read", ["list", "read"], max_calls=4)
    spec_budget = _spec("cell-budget", ["read"], max_calls=2)
    (approved / "cell-read.json").write_text(json.dumps(spec_read, ensure_ascii=False), encoding="utf-8")
    (approved / "cell-budget.json").write_text(json.dumps(spec_budget, ensure_ascii=False), encoding="utf-8")
    inp = td / "input"
    inp.mkdir()
    (inp / "a.txt").write_text("alpha\n", encoding="utf-8")
    (inp / "b.txt").write_text("beta\n", encoding="utf-8")
    before_spec = {p.name: p.read_bytes() for p in approved.iterdir()}

    bridge = GasBridge(
        node_private_key=node_priv,
        owner_public_key=owner_pub,
        project="project-alpha",
        cells=["cell-read", "cell-budget"],
        forge_home=forge_home,
        audit_path=td / "bridge-audit.jsonl",
        work_dir=td / "work",
        now_fn=lambda: now[0],
    )
    server = create_bridge_server(bridge, port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    def cap(**overrides) -> dict:
        claims = {
            "schema": CAPABILITY_SCHEMA,
            "cap_id": "cap-1",
            "issuer": "owner:" + owner_hex,
            "subject": "agent:main",
            "level": "A2",
            "project": "project-alpha",
            "aud": bridge.node_id,
            "action": ACTION_FORGE,
            "resource": "cell:cell-read",
            "limits": {"max_calls": 4, "timeout_s": 5},
            "iat": now[0] - 10,
            "exp": now[0] + 300,
            "nonce": "nonce-1",
        }
        claims.update(overrides)
        return sign_object(claims, owner_priv)

    def code(capability: dict, **kw) -> tuple[str, bool]:
        try:
            bridge.verify_capability(capability, **kw)
            return "", True
        except Exception as error:  # noqa: BLE001
            return getattr(error, "code", ""), False

    try:
        # 1. signed metadata, no secrets
        st, manifest = _http(port, "GET", "/manifest")
        check("manifest 200 + Ed25519 node signature + node_pub binding",
              st == 200 and verify_object(manifest, node_pub)
              and manifest.get("node_id") == node_pub_text
              and manifest.get("node_pub") == node_pub_text
              and manifest.get("owner_pub") == "ed25519:" + owner_hex
              and manifest.get("schema") == BRIDGE_SCHEMA)
        check("manifest: read-only, not_supported /auth /deed /run, limits",
              manifest.get("read_only") is True
              and set(["/auth", "/deed", "/deed/verify", "/run", "/v1/bridges/open"]) <= set(manifest.get("not_supported", []))
              and manifest.get("actions") == [ACTION_FORGE]
              and manifest.get("limits", {}).get("max_calls") == 8
              and "owner-signed" in manifest.get("trust", ""))
        check("manifest: no private/seed material", "private" not in json.dumps(manifest).lower()
              and key_to_hex(node_priv) not in json.dumps(manifest)
              and key_to_hex(owner_priv) not in json.dumps(manifest))
        st, health = _http(port, "GET", "/health")
        check("health 200 + signed + read-only + no_root_ui_state",
              st == 200 and verify_object(health, node_pub)
              and health.get("status") == "ok" and health.get("node_id") == node_pub_text
              and health.get("read_only") is True and health.get("no_root_ui_state") is True)
        st, npub = _http(port, "GET", "/node_pub")
        check("node_pub 200 + public keys only",
              st == 200 and npub.get("node_pub") == node_pub_text
              and npub.get("owner_pub") == "ed25519:" + owner_hex
              and key_to_hex(node_priv) not in json.dumps(npub))
        st, surface = _http(port, "GET", "/surface/json")
        check("surface 200: read-only, no /auth /deed /run",
              st == 200 and surface.get("read_only") is True
              and surface.get("schema") == "herness.gas-bridge-surface.v1"
              and "/auth" not in surface.get("surface", []))

        # 2. forbidden trust endpoints / signing oracle
        for path in ("/auth", "/deed", "/deed/verify", "/run", "/v1/bridges/open"):
            st_get, _ = _http(port, "GET", path)
            st_post, _ = _http(port, "POST", path, {"x": 1})
            check(f"forbidden {path}: GET/POST 404 (no /auth, /deed oracle, /run)",
                  st_get == 404 and st_post == 404, (st_get, st_post))

        # 3. owner-signed capability is the anchor
        good = cap(nonce="nonce-good")
        err, ok = code(good, cell="cell-read")
        check("capability: valid owner-signed A2 accepted (action/resource/limits/TTL/nonce)",
              ok and err == "", (err, good))
        st, res_no_cap = _http(port, "POST", "/tasks", {"cell": "cell-read", "input": str(inp)})
        check("POST /tasks: no capability → 403 CAPABILITY_REQUIRED",
              st == 403 and res_no_cap.get("error") == "CAPABILITY_REQUIRED", (st, res_no_cap))
        st, res_bearer = _http(port, "POST", "/tasks", {"cell": "cell-read", "input": str(inp)},
                               headers={"Authorization": "Bearer owner"})
        check("POST /tasks: Bearer/Authorization is not trusted → 403",
              st == 403 and res_bearer.get("error") == "CAPABILITY_REQUIRED", (st, res_bearer))
        wrong_owner = sign_object({k: v for k, v in good.items() if k != "sig"}, Ed25519PrivateKey.generate())
        err, ok = code(wrong_owner, cell="cell-read")
        check("capability: wrong owner signature rejected", not ok and err == "CAPABILITY_SIGNATURE", err)
        tampered = dict(good)
        tampered["nonce"] = "nonce-tampered"
        err, ok = code(tampered, cell="cell-read")
        check("capability: tampered claims (bad sig) rejected", not ok and err == "CAPABILITY_SIGNATURE", err)
        for name, overrides, expected in [
            ("bad level A1", {"level": "A1"}, "CAPABILITY_LEVEL"),
            ("expired", {"iat": now[0] - 100, "exp": now[0] - 1}, "CAPABILITY_EXPIRED"),
            ("iat in future", {"iat": now[0] + 120, "exp": now[0] + 300}, "CAPABILITY_INVALID"),
            ("TTL too long", {"iat": now[0] - 10, "exp": now[0] + 5000}, "CAPABILITY_TTL"),
        ]:
            err, ok = code(cap(nonce=f"n-{len(CHECKS)}", **overrides), cell="cell-read")
            check(f"negative level/TTL/time: {name} rejected", not ok and err == expected, err)
        for name, overrides, expected in [
            ("wrong action", {"action": "herness.bridge.open"}, "CAPABILITY_ACTION"),
            ("wrong aud", {"aud": "ed25519:other"}, "CAPABILITY_AUDIENCE"),
            ("wrong issuer", {"issuer": "owner:other"}, "CAPABILITY_INVALID"),
            ("cell not in allowlist", {"resource": "cell:cell-other"}, "CELL_NOT_ALLOWED"),
            ("cross-project", {"project": "project-beta"}, "CROSS_PROJECT"),
            ("limits max_calls too big", {"limits": {"max_calls": 9, "timeout_s": 5}}, "CAPABILITY_LIMITS"),
            ("limits timeout too big", {"limits": {"max_calls": 4, "timeout_s": 99}}, "CAPABILITY_LIMITS"),
            ("limits unknown field", {"limits": {"max_calls": 4, "timeout_s": 5, "write": True}}, "CAPABILITY_LIMITS"),
            ("unknown field", {"auth_level": "owner"}, "CAPABILITY_INVALID"),
        ]:
            err, ok = code(cap(nonce=f"n-{len(CHECKS)}", **overrides), cell="cell-read")
            check(f"negative scope/trust: {name} rejected", not ok and err == expected, err)
        err, ok = code(cap(nonce="n-cell-mismatch"), cell="cell-budget")
        check("negative scope: resource cell != requested cell rejected", not ok and err == "CAPABILITY_SCOPE", err)
        err, ok = code(cap(nonce="n-aud-bridge", aud="herness.gas-bridge.v1"), cell="cell-read")
        check("capability aud=bridge family accepted", ok and err == "", err)

        # 4. read-only cell forge + signed artifact/deed
        run_cap = cap(cap_id="cap-run", nonce="nonce-run", resource="cell:cell-read")
        body = {"capability": run_cap, "cell": "cell-read", "input": str(inp), "query": "alpha"}
        st, result = _http(port, "POST", "/tasks", body)
        ok_task = st == 200 and result.get("status") == "completed" and result.get("verdict") == "PASS"
        check("POST /tasks: valid capability runs read-only cell forge → completed", ok_task, (st, result))
        if ok_task:
            artifact = result["artifact"]
            deed = result["deed"]
            check("artifact: schema/digest/bytes/producer + node signature",
                  artifact.get("schema") == ARTIFACT_SCHEMA
                  and artifact.get("producer") == node_pub_text
                  and artifact.get("producer_pub") == node_pub_text
                  and verify_artifact(artifact, node_pub)
                  and "alpha" in json.dumps(artifact.get("payload"), ensure_ascii=False)
                  and "beta" in json.dumps(artifact.get("payload"), ensure_ascii=False))
            check("deed: schema/verdict/artifact digest/capability hash/executor + signature",
                  deed.get("schema") == DEED_SCHEMA and deed.get("verdict") == "PASS"
                  and deed.get("output_digest") == artifact.get("digest")
                  and deed.get("artifact_digest") == artifact.get("digest")
                  and deed.get("capability_hash") == capability_hash(run_cap)
                  and deed.get("executor") == node_pub_text
                  and verify_deed(deed, node_pub, artifact=artifact))
            check("verifiers: independent node pub verifies; owner pub does NOT verify artifact/deed",
                  verify_artifact(artifact, node_pub) and not verify_artifact(artifact, owner_pub)
                  and verify_deed(deed, node_pub, artifact=artifact)
                  and not verify_deed(deed, owner_pub, artifact=artifact))
            # output tamper negatives
            art_tampered = json.loads(json.dumps(artifact))
            art_tampered["payload"]["run"]["calls"] = 999
            check("negative output tamper: artifact payload modified → verify fails",
                  not verify_artifact(art_tampered, node_pub)
                  and not verify_deed(deed, node_pub, artifact=art_tampered))
            art_sign_tampered = json.loads(json.dumps(artifact))
            art_sign_tampered["payload"]["cell"] = "cell-budget"
            art_sign_tampered["digest"] = "sha256:" + "0" * 64
            check("negative output tamper: artifact digest/sig modified → verify fails",
                  not verify_artifact(art_sign_tampered, node_pub))
            deed_tampered = json.loads(json.dumps(deed))
            deed_tampered["output_digest"] = "sha256:" + "f" * 64
            deed_tampered["artifact_digest"] = deed_tampered["output_digest"]
            check("negative output tamper: deed output_digest modified → verify fails",
                  not verify_deed(deed_tampered, node_pub, artifact=artifact))
            deed_metrics = json.loads(json.dumps(deed))
            deed_metrics["metrics"]["calls"] = 999
            check("negative output tamper: deed metrics modified → signature fails",
                  not verify_deed(deed_metrics, node_pub, artifact=artifact))
            # replay same capability
            st_replay, replay = _http(port, "POST", "/tasks", body)
            check("negative replay: same nonce/capability second POST → 403 CAPABILITY_REPLAY",
                  st_replay == 403 and replay.get("error") == "CAPABILITY_REPLAY", (st_replay, replay))
        else:
            check("negative output tamper: artifact/deed checks skipped because task failed (FAIL)", False)
            check("negative replay: skipped because task failed (FAIL)", False)

        # 5. capability limit cannot exceed approved spec budget
        budget_cap = cap(cap_id="cap-budget", nonce="nonce-budget", resource="cell:cell-budget",
                         limits={"max_calls": 1, "timeout_s": 5})
        st_b, res_b = _http(port, "POST", "/tasks", {"capability": budget_cap, "cell": "cell-budget", "input": str(inp)})
        check("limits: lower max_calls is enforced; cell budget_exhausted → 403 CELL_STATUS (fail-closed)",
              st_b == 403 and res_b.get("error") == "CELL_STATUS", (st_b, res_b))
        # replay of a consumed failed capability is also rejected
        st_b2, res_b2 = _http(port, "POST", "/tasks", {"capability": budget_cap, "cell": "cell-budget", "input": str(inp)})
        check("replay: consumed nonce rejected even after cell refusal",
              st_b2 == 403 and res_b2.get("error") == "CAPABILITY_REPLAY", (st_b2, res_b2))

        # 6. body validation and GAS insecure inputs
        st_bad, bad = _http(port, "POST", "/tasks", {"capability": good, "cell": "cell-read", "input": str(inp), "auth_level": "owner"})
        check("body: unknown auth_level field rejected 400", st_bad == 400 and bad.get("error") == "BAD_REQUEST", (st_bad, bad))
        st_shape, bad_shape = _http(port, "POST", "/tasks", {"cell": "cell-read", "input": str(inp)})
        check("body: missing capability rejected 400/403", st_shape in (400, 403), (st_shape, bad_shape))
        st_manifest_post, _ = _http(port, "POST", "/manifest", {})
        check("method: POST /manifest → 405", st_manifest_post == 405, st_manifest_post)

        # 7. read-only invariants: source approved specs untouched, no root/UI/state
        after_spec = {p.name: p.read_bytes() for p in approved.iterdir()}
        check("read-only: source approved specs unchanged", after_spec == before_spec)
        check("no active root/UI/state touched: only temp forge-home/audit used",
              str(forge_home).startswith(str(td))
              and str(td / "bridge-audit.jsonl").startswith(str(td)))
        audit = bridge.audit_events()
        check("audit: task events + hash-chain present, no input/output/secret content",
              len(audit) >= 2 and all("prev" in e and "hash" in e for e in audit)
              and "alpha" not in json.dumps(audit) and "beta" not in json.dumps(audit)
              and key_to_hex(owner_priv) not in json.dumps(audit)
              and key_to_hex(node_priv) not in json.dumps(audit))
        check("audit: chain links prev == previous hash",
              all(audit[i]["prev"] == audit[i-1]["hash"] for i in range(1, len(audit))))
        audit_file = (td / "bridge-audit.jsonl").read_text(encoding="utf-8")
        check("audit file: JSONL, no bodies/secrets", "alpha" not in audit_file and "beta" not in audit_file
              and len(audit_file.splitlines()) == len(audit))

    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)

    # 8. static P1 test vectors (public keys only; signature/format)
    vec = ROOT / "compat" / "gas" / "bridge"
    try:
        v_owner = load_public_key((vec / "keys" / "owner.pub").read_text(encoding="utf-8"))
        v_node = load_public_key((vec / "keys" / "node.pub").read_text(encoding="utf-8"))
        v_manifest = json.loads((vec / "manifest.json").read_text(encoding="utf-8"))
        v_health = json.loads((vec / "health.json").read_text(encoding="utf-8"))
        v_cap = json.loads((vec / "capability.json").read_text(encoding="utf-8"))
        v_artifact = json.loads((vec / "artifact.json").read_text(encoding="utf-8"))
        v_deed = json.loads((vec / "deed.json").read_text(encoding="utf-8"))
        check("vectors: manifest/health signed by node pubkey",
              verify_object(v_manifest, v_node) and verify_object(v_health, v_node))
        check("vectors: capability signed by owner pubkey + schema/fields",
              verify_object(v_cap, v_owner) and v_cap.get("schema") == CAPABILITY_SCHEMA
              and v_cap.get("action") == ACTION_FORGE and v_cap.get("level") == "A2")
        check("vectors: artifact verifies with node pubkey (digest+signature)",
              verify_artifact(v_artifact, v_node))
        check("vectors: deed verifies with node pubkey + artifact binding + T-142 digests",
              verify_deed(v_deed, v_node, artifact=v_artifact)
              and v_deed.get("law_stack_digest") and v_deed.get("policy_digest"))
    except (OSError, ValueError, KeyError) as error:
        check("vectors: static P1 vectors load (FAIL)", False, error)

    passed = sum(1 for _, ok, _ in CHECKS if ok)
    failed = [name for name, ok, _ in CHECKS if not ok]
    for name, ok, detail in CHECKS:
        print(("OK  " if ok else "FAIL") + " " + name + ((" :: " + detail) if not ok and detail else ""))
    print(f"T-140: {passed}/{len(CHECKS)} checks passed")
    if failed:
        print("FAILED: " + "; ".join(failed))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
