"""T-141: herness.provider.v1 v0 — read-only law-aware API provider (temp only).

Проверяет manifest/health/cells/law/policy.evaluate/bridges.check, owner-signed
Ed25519 capability, fail-closed CONFLICT/UNDETERMINED/uncovered/liveness, запрет
/auth, /deed, /run, write-shell-network, отсутствие записей store, подписи и
отсутствие секретов/тел в ответах/логах. Сервер — только 127.0.0.1:0 в temp.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
except Exception as exc:  # pragma: no cover — CI selftest без cryptography
    print(f"T-141: SKIP (нет cryptography: {type(exc).__name__}; нужен Ed25519)")
    raise SystemExit(0)

from provider.crypto import (  # noqa: E402
    canonical_bytes, key_to_hex, public_key_text, sign_capability, sign_object,
    verify_object,
)
from provider.errors import LawError, ProviderError  # noqa: E402
from provider.law import LawEvaluator  # noqa: E402
from provider.server import create_provider_server  # noqa: E402

CASES = []


def check(name, cond, detail=""):
    CASES.append((name, bool(cond), detail))


def _write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _stacks() -> list[dict]:
    good_modules = ["ca-pipeda-4-10-2"]
    good_lex = "examples/01-delivery-ok.lex.json"
    return [
        {"id": "law:alice", "cell_id": "citizen:alice", "nomos": {"modules": good_modules},
         "lexspec": {"statement": good_lex}, "allowed_actions": ["read", "search"],
         "resources": ["project:archive"], "liveness": []},
        {"id": "law:bob", "cell_id": "citizen:bob", "nomos": {"modules": good_modules},
         "lexspec": {"statement": good_lex}, "allowed_actions": ["read", "search"],
         "resources": ["project:archive", "project:shared"], "liveness": []},
        {"id": "law:conflict", "cell_id": "citizen:conflict",
         "nomos": {"modules": ["local-continue-processing", "model-consent-revocable"]},
         "lexspec": {"statement": good_lex}, "allowed_actions": ["read"], "resources": ["project:archive"]},
        {"id": "law:undet", "cell_id": "citizen:undet",
         "nomos": {"modules": ["model-consent-revocable", "uk-gdpr-art-5-1-a"]},
         "lexspec": {"statement": good_lex}, "allowed_actions": ["read"], "resources": ["project:archive"]},
        {"id": "law:gaps", "cell_id": "citizen:gaps", "nomos": {"modules": ["ca-pipeda-4-10"]},
         "lexspec": {"statement": good_lex}, "allowed_actions": ["read"], "resources": ["project:archive"]},
        {"id": "law:lexrefused", "cell_id": "citizen:lexrefused", "nomos": {"modules": good_modules},
         "lexspec": {"statement": "examples/02-opposite-conflict.lex.json"},
         "allowed_actions": ["read"], "resources": ["project:archive"]},
        {"id": "law:lexopen", "cell_id": "citizen:lexopen", "nomos": {"modules": good_modules},
         "lexspec": {"statement": "examples/05-open-term.lex.json"},
         "allowed_actions": ["read"], "resources": ["project:archive"]},
        {"id": "law:live", "cell_id": "citizen:live", "nomos": {"modules": good_modules},
         "lexspec": {"statement": good_lex}, "allowed_actions": ["read", "search"],
         "resources": ["project:archive"], "liveness": ["duty:report"]},
        {"id": "law:peerconflict", "cell_id": "citizen:peerconflict",
         "nomos": {"modules": ["local-continue-processing", "model-consent-revocable"]},
         "lexspec": {"statement": good_lex}, "allowed_actions": ["read"], "resources": ["project:archive"]},
        {"id": "law:peerundet", "cell_id": "citizen:peerundet",
         "nomos": {"modules": ["model-consent-revocable", "uk-gdpr-art-5-1-a"]},
         "lexspec": {"statement": good_lex}, "allowed_actions": ["read"], "resources": ["project:archive"]},
    ]


def main() -> int:
    with tempfile.TemporaryDirectory() as td_str:
        td = Path(td_str)
        owner_priv = Ed25519PrivateKey.generate()
        provider_priv = Ed25519PrivateKey.generate()
        owner_pub = owner_priv.public_key()
        provider_pub = provider_priv.public_key()
        owner_hex = key_to_hex(owner_pub)
        provider_hex = key_to_hex(provider_priv)
        (td / "owner.pub").write_text(owner_hex + "\n", encoding="utf-8")
        (td / "provider.key").write_text(provider_hex + "\n", encoding="utf-8")
        stacks = _stacks()
        _write_json(td / "stacks.json", {"schema": "herness.law-stacks.v1", "stacks": stacks})
        cells = [
            {"id": s["cell_id"], "kind": "citizen", "parent": None, "law_stack_id": s["id"]}
            for s in stacks
        ]
        _write_json(td / "cells.json", {"schema": "herness.cells.v1", "cells": cells})
        # sidecar только 127.0.0.1:0; parts — pinned repo parts
        server = create_provider_server(td / "cells.json", td / "stacks.json",
                                        td / "owner.pub", td / "provider.key",
                                        parts_root=ROOT / "parts", port=0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        provider = server.provider
        base = f"http://127.0.0.1:{server.server_address[1]}"
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        store_before = {p: hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in td.rglob("*") if p.is_file()}
        now = time.time()

        def cap(action: str, cell: str, resource: str, *, key=None, exp=None, iat=None,
                aud=None, subject="agent:main", nonce="n-1", law=None, cap_id="cap-1") -> dict:
            stack_id = provider.cells[cell]["law_stack_id"]
            digest = provider.evaluator.stack_digest(stack_id)
            claims = {
                "schema": "herness.capability.v1", "cap_id": cap_id,
                "issuer": "owner:" + owner_hex, "subject": subject,
                "cell_id": cell, "aud": aud or provider.node_id, "action": action,
                "resource": resource, "law_stack_digest": law or digest,
                "iat": now - 5 if iat is None else iat,
                "exp": now + 3600 if exp is None else exp,
                "nonce": nonce,
            }
            return sign_capability(claims, key or owner_priv)

        def req(method: str, path: str, body=None, capability=None, extra_headers=None):
            data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
            request = urllib.request.Request(base + path, data=data, method=method)
            if data is not None:
                request.add_header("Content-Type", "application/json")
            if capability is not None:
                raw = json.dumps(capability, ensure_ascii=False).encode("utf-8")
                request.add_header("X-Herness-Capability",
                                   base64.urlsafe_b64encode(raw).decode("ascii").rstrip("="))
            for k, v in (extra_headers or {}).items():
                request.add_header(k, v)
            try:
                with opener.open(request, timeout=30) as response:
                    status, raw = response.status, response.read()
            except urllib.error.HTTPError as error:
                status, raw = error.code, error.read()
            try:
                payload = json.loads(raw.decode("utf-8")) if raw else {}
            except ValueError:
                payload = {"_raw": raw.decode("utf-8", errors="replace")[:200]}
            return status, payload, raw.decode("utf-8", errors="replace")

        # 1. manifest/health подписаны, read-only, cell=citizen, без /auth,/deed,/run.
        status, manifest, text = req("GET", "/.well-known/herness-provider")
        check("manifest: 200, schema, подпись провайдера валидна",
              status == 200 and manifest.get("schema") == "herness.provider.v1"
              and verify_object(manifest, provider_pub) and manifest.get("node_id") == provider.node_id)
        check("manifest: только citizen, writes/shell/outbound_network/self_mod=false",
              manifest.get("capabilities", {}).get("cells") == ["citizen"]
              and manifest["capabilities"]["writes"] is False
              and manifest["capabilities"]["shell"] is False
              and manifest["capabilities"]["outbound_network"] is False
              and manifest["capabilities"]["self_mod"] is False
              and manifest.get("law_profile", {}).get("pinned", {}).get("nomos")
              and manifest.get("law_profile", {}).get("pinned", {}).get("lexspec"))
        check("manifest: не заявляет /auth,/deed,/run/open и не содержит private key",
              all(x in manifest.get("not_supported", []) for x in ("/auth", "/deed", "/run", "/v1/bridges/open"))
              and provider_hex not in text and owner_hex + " " not in text)
        check("manifest: not_claimed содержит legal validity/completeness",
              any("legal validity" in str(x) for x in manifest.get("not_claimed", []))
              and any("completeness" in str(x) for x in manifest.get("not_claimed", [])))
        status, health, htext = req("GET", "/v1/health")
        check("health: 200, подпись, law runtimes, read-only, без private key",
              status == 200 and health.get("status") == "ok"
              and verify_object(health, provider_pub)
              and health.get("law_runtimes", {}).get("nomos")
              and health.get("read_only") is True and provider_hex not in htext)

        # 2. cells/law требуют owner-signed capability; без/поддельный/неверный → 403.
        c_cell = cap("herness.cell.read", "citizen:alice", "cell:citizen:alice")
        st, cell, ctext = req("GET", "/v1/cells/citizen:alice", capability=c_cell)
        check("cells: owner capability → 200, kind=citizen, parent=None, digest",
              st == 200 and cell.get("cell", {}).get("kind") == "citizen"
              and cell["cell"].get("parent") is None and cell["cell"].get("law_stack_digest")
              and provider_hex not in ctext)
        st_none, err_none, _ = req("GET", "/v1/cells/citizen:alice")
        st_fake, err_fake, _ = req("GET", "/v1/cells/citizen:alice",
                                   capability={**c_cell, "sig": "ed25519:" + "00" * 64})
        wrong_key_cap = cap("herness.cell.read", "citizen:alice", "cell:citizen:alice",
                            key=Ed25519PrivateKey.generate())
        st_wrong, err_wrong, _ = req("GET", "/v1/cells/citizen:alice", capability=wrong_key_cap)
        st_action, err_action, _ = req("GET", "/v1/cells/citizen:alice",
                                       capability=cap("herness.law.read", "citizen:alice", "cell:citizen:alice"))
        st_exp, err_exp, _ = req("GET", "/v1/cells/citizen:alice",
                                 capability=cap("herness.cell.read", "citizen:alice", "cell:citizen:alice", exp=now - 1))
        st_aud, err_aud, _ = req("GET", "/v1/cells/citizen:alice",
                                 capability=cap("herness.cell.read", "citizen:alice", "cell:citizen:alice", aud="other"))
        check("cells: без/поддельный/неверный owner-ключ/action/exp/aud → 403",
              st_none == 403 and err_none.get("error") == "CAPABILITY_REQUIRED"
              and st_fake == 403 and err_fake.get("error") == "CAPABILITY_INVALID"
              and st_wrong == 403 and err_wrong.get("error") == "CAPABILITY_INVALID"
              and st_action == 403 and err_action.get("error") == "CAPABILITY_ACTION"
              and st_exp == 403 and err_exp.get("error") == "CAPABILITY_EXPIRED"
              and st_aud == 403 and err_aud.get("error") == "CAPABILITY_AUDIENCE")
        unknown_claims = {
            "schema": "herness.capability.v1", "cap_id": "cap-unknown",
            "issuer": "owner:" + owner_hex, "subject": "agent:main",
            "cell_id": "citizen:nobody", "aud": provider.node_id,
            "action": "herness.cell.read", "resource": "cell:citizen:nobody",
            "law_stack_digest": provider.cells["citizen:alice"]["law_stack_digest"],
            "iat": now - 5, "exp": now + 3600, "nonce": "n-unknown",
        }
        st_unknown, err_unknown, _ = req(
            "GET", "/v1/cells/citizen:nobody",
            capability=sign_capability(unknown_claims, owner_priv))
        check("cells: неизвестная ячейка → 404", st_unknown == 404 and err_unknown.get("error") == "UNKNOWN_CELL")

        c_law = cap("herness.law.read", "citizen:alice", "law:citizen:alice")
        st, law_resp, ltext = req("GET", "/v1/cells/citizen:alice/law", capability=c_law)
        law_obj = law_resp.get("law", {})
        check("law: 200, nomos COMPATIBLE/lexspec CHECKED_ANCHORED, digest, not_claimed",
              st == 200 and law_obj.get("nomos", {}).get("verdict") == "COMPATIBLE"
              and law_obj.get("lexspec", {}).get("verdict") == "CHECKED_ANCHORED"
              and law_obj.get("law_stack_digest", "").startswith("sha256:")
              and law_obj.get("allow") is True
              and any("legal validity" in str(x) for x in law_obj.get("not_claimed", []))
              and law_obj.get("pinned_parts", {}).get("nomos", {}).get("commit")
              and provider_hex not in ltext)
        st, _, _ = req("GET", "/v1/cells/citizen:alice/law",
                       capability=cap("herness.cell.read", "citizen:alice", "law:citizen:alice"))
        check("law: неверный action → 403", st == 403)

        # 3. policy.evaluate: allow + строгие отказы/fail-closed.
        cap_policy = cap("herness.policy.evaluate", "citizen:alice", "project:archive")
        body_ok = {"cell": "citizen:alice", "subject": "agent:main", "action": "read",
                   "resource": "project:archive",
                   "law_stack_digest": provider.cells["citizen:alice"]["law_stack_digest"],
                   "capability": cap_policy, "dry_run": True}
        st, allow, atext = req("POST", "/v1/policy/evaluate", body_ok)
        check("policy: allow (dry-run), policy_digest, без capability/секретов в ответе",
              st == 200 and allow.get("decision") == "allow"
              and allow.get("dry_run") is True and allow.get("read_only") is True
              and allow.get("policy_digest", "").startswith("sha256:")
              and allow.get("law_stack_digest") == body_ok["law_stack_digest"]
              and "capability" not in allow and provider_hex not in atext)
        # capability/валидация
        st, err, _ = req("POST", "/v1/policy/evaluate", {**body_ok, "dry_run": False})
        check("policy: dry_run=false → 400 (никакого write/исполнения)",
              st in (400, 403) or err.get("error") == "DRY_RUN_REQUIRED")
        st, err, _ = req("POST", "/v1/policy/evaluate", {**body_ok, "extra": "x"})
        check("policy: неизвестное поле → 400", st == 400 and err.get("error") == "UNKNOWN_FIELD")
        st, err, _ = req("POST", "/v1/policy/evaluate",
                         {**body_ok, "law_stack_digest": "sha256:" + "0" * 64})
        check("policy: неверный law digest → 403", st == 403 and err.get("error") == "LAW_DIGEST_MISMATCH")
        st, err, _ = req("POST", "/v1/policy/evaluate",
                         {**body_ok, "capability": cap("herness.cell.read", "citizen:alice", "project:archive")})
        check("policy: capability не того action → 403", st == 403 and err.get("error") == "CAPABILITY_ACTION")
        st, err, _ = req("POST", "/v1/policy/evaluate", {**body_ok, "subject": "agent:other"})
        check("policy: subject не совпадает с capability → 403",
              st == 403 and err.get("error") == "CAPABILITY_SCOPE")

        def policy_for(cell_id: str, action: str, resource: str, *, expect_status=200, **kwargs):
            body = {"cell": cell_id, "subject": "agent:main", "action": action,
                    "resource": resource,
                    "law_stack_digest": provider.cells[cell_id]["law_stack_digest"],
                    "capability": cap("herness.policy.evaluate", cell_id, resource, **kwargs),
                    "dry_run": True}
            return req("POST", "/v1/policy/evaluate", body)

        st, deny, _ = policy_for("citizen:conflict", "read", "project:archive")
        check("policy: CONFLICT → deny LAW_CONFLICT (fail-closed)",
              st == 200 and deny.get("decision") == "deny" and "LAW_CONFLICT" in deny.get("refusal_codes", []))
        st, deny, _ = policy_for("citizen:undet", "read", "project:archive")
        check("policy: UNDETERMINED → deny LAW_UNDETERMINED (fail-closed)",
              st == 200 and deny.get("decision") == "deny" and "LAW_UNDETERMINED" in deny.get("refusal_codes", []))
        st, deny, _ = policy_for("citizen:gaps", "read", "project:archive")
        check("policy: nomos gaps → deny UNCOVERED-ATOM",
              st == 200 and deny.get("decision") == "deny" and "UNCOVERED-ATOM" in deny.get("refusal_codes", []))
        st, deny, _ = policy_for("citizen:lexrefused", "read", "project:archive")
        check("policy: lexspec REFUSED → deny LEXSPEC_REFUSED",
              st == 200 and deny.get("decision") == "deny" and "LEXSPEC_REFUSED" in deny.get("refusal_codes", []))
        st, deny, _ = policy_for("citizen:lexopen", "read", "project:archive")
        check("policy: lexspec CHECKED/open → deny UNCOVERED-ATOM",
              st == 200 and deny.get("decision") == "deny" and "UNCOVERED-ATOM" in deny.get("refusal_codes", []))
        st, deny, _ = policy_for("citizen:live", "duty:report", "project:archive")
        check("policy: liveness/positive duty → deny NOT-TRANSLATABLE-LIVENESS",
              st == 200 and deny.get("decision") == "deny"
              and "NOT-TRANSLATABLE-LIVENESS" in deny.get("refusal_codes", []))
        st, deny, _ = policy_for("citizen:alice", "write", "project:archive")
        check("policy: action не разрешён → deny ACTION_NOT_ALLOWED",
              st == 200 and deny.get("decision") == "deny" and "ACTION_NOT_ALLOWED" in deny.get("refusal_codes", []))
        st, deny, _ = policy_for("citizen:alice", "read", "project:secret")
        check("policy: resource не разрешён → deny RESOURCE_NOT_ALLOWED",
              st == 200 and deny.get("decision") == "deny"
              and "RESOURCE_NOT_ALLOWED" in deny.get("refusal_codes", []))
        check("policy: deny-ответы содержат not_claimed и digest, не capability",
              deny.get("policy_digest", "").startswith("sha256:")
              and "not_claimed" in deny and "capability" not in deny)

        # 4. bridges.check: allow без открытия; fail-closed на conflict/undetermined/liveness/scope.
        def bridge_for(peer: str, actions=None, resources=None, *, self_id="citizen:alice",
                       expect_status=None, **kwargs):
            actions = actions or ["read", "search"]
            resources = resources or ["project:archive"]
            body = {"cell": self_id, "peer": peer, "actions": actions, "resources": resources,
                    "law_stack_digest": provider.cells[self_id]["law_stack_digest"],
                    "capability": cap("herness.bridge.check", self_id,
                                      f"bridge:{self_id}->{peer}", **kwargs),
                    "dry_run": True}
            if peer in provider.cells:
                body["peer_law_stack_digest"] = provider.cells[peer]["law_stack_digest"]
            return req("POST", "/v1/bridges/check", body)

        st, bridge, btext = bridge_for("citizen:bob")
        check("bridges: allow, bridge_id=pending, created/opened=false, digests, no secrets",
              st == 200 and bridge.get("decision") == "allow"
              and bridge.get("bridge_id") == "pending" and bridge.get("created") is False
              and bridge.get("opened") is False and bridge.get("policy_digest", "").startswith("sha256:")
              and provider_hex not in btext and "capability" not in bridge)
        st, deny, _ = bridge_for("citizen:peerconflict")
        check("bridges: CONFLICT peer → 403 deny LAW_CONFLICT, не открыт",
              st == 403 and deny.get("decision") == "deny"
              and "LAW_CONFLICT" in deny.get("refusal_codes", [])
              and deny.get("bridge_id") == "pending" and deny.get("opened") is False)
        st, deny, _ = bridge_for("citizen:peerundet")
        check("bridges: UNDETERMINED peer → 403 deny LAW_UNDETERMINED",
              st == 403 and deny.get("decision") == "deny"
              and "LAW_UNDETERMINED" in deny.get("refusal_codes", []))
        st, deny, _ = bridge_for("citizen:bob", actions=["duty:report"], resources=["project:archive"],
                                 self_id="citizen:live")
        check("bridges: liveness action → 403 deny NOT-TRANSLATABLE-LIVENESS",
              st == 403 and deny.get("decision") == "deny"
              and "NOT-TRANSLATABLE-LIVENESS" in deny.get("refusal_codes", []))
        st, deny, _ = bridge_for("citizen:bob", actions=["write"], resources=["project:archive"])
        check("bridges: action вне обоих allowed → 403 BRIDGE_NOT_COMPATIBLE",
              st == 403 and deny.get("decision") == "deny"
              and "BRIDGE_NOT_COMPATIBLE" in deny.get("refusal_codes", []))
        st, deny, _ = bridge_for("citizen:bob", actions=["read"], resources=["project:secret"])
        check("bridges: resource вне обоих allowed → 403 BRIDGE_NOT_COMPATIBLE",
              st == 403 and deny.get("decision") == "deny"
              and "BRIDGE_NOT_COMPATIBLE" in deny.get("refusal_codes", []))
        # bridge capability resource неверный → 403; неизвестный peer → 404.
        body_bad = {"cell": "citizen:alice", "peer": "citizen:bob", "actions": ["read"],
                    "resources": ["project:archive"],
                    "law_stack_digest": provider.cells["citizen:alice"]["law_stack_digest"],
                    "capability": cap("herness.bridge.check", "citizen:alice", "bridge:wrong",),
                    "dry_run": True}
        st_bad, err_bad, _ = req("POST", "/v1/bridges/check", body_bad)
        st_unknown, err_unknown, _ = bridge_for("citizen:nobody", self_id="citizen:alice")
        check("bridges: неверный capability scope → 403, неизвестный peer → 404",
              st_bad == 403 and err_bad.get("error") == "CAPABILITY_SCOPE"
              and st_unknown == 404 and err_unknown.get("error") == "UNKNOWN_CELL")

        # 5. Запрещённые endpoints/методы и отсутствие /auth,/deed,/run.
        forbidden_ok = True
        for path in ("/auth", "/deed", "/run", "/v1/bridges/open", "/v1/law/adopt"):
            for method in ("GET", "POST"):
                st, payload, _ = req(method, path, body={} if method == "POST" else None)
                if st not in (404, 405):
                    forbidden_ok = False
        st_post_cells, _, _ = req("POST", "/v1/cells", body={})
        st_get_policy, _, _ = req("GET", "/v1/policy/evaluate")
        st_bearer, err_bearer, _ = req("GET", "/v1/cells/citizen:alice",
                                       extra_headers={"Authorization": "Bearer test-token"})
        check("forbidden: /auth,/deed,/run,/bridges/open,/law/adopt → 404/405",
              forbidden_ok and st_post_cells in (404, 405) and st_get_policy == 405)
        check("auth: Bearer без owner-capability не принимается", st_bearer == 403
              and err_bearer.get("error") == "CAPABILITY_REQUIRED")

        # 6. v0 не принимает не-citizen типы (союзы — T-146, не реализуем).
        bad_cells = td / "cells-bad.json"
        _write_json(bad_cells, {"schema": "herness.cells.v1",
                                "cells": [{"id": "citizen:alice", "kind": "union", "parent": None,
                                           "law_stack_id": "law:alice"}]})
        try:
            create_provider_server(bad_cells, td / "stacks.json", td / "owner.pub",
                                   td / "provider.key", parts_root=ROOT / "parts", port=0)
            bad_kind_ok = False
        except LawError:
            bad_kind_ok = True
        check("v0: kind!=citizen (союз) отвергается; союзы — future T-146", bad_kind_ok)

        # 7. Read-only: store/keys не изменены, никаких новых файлов; нет утечки ключей/тел в ответах.
        store_after = {p: hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in td.rglob("*") if p.is_file() and p.name != "cells-bad.json"}
        check("read-only: файлы store/ключей/стейков не изменены, новых файлов нет",
              store_before == store_after)
        all_texts = [text, htext, ctext, ltext, atext, btext]
        check("secrets: private key/capability sig/сырой ответ не попали в ответы",
              all(provider_hex not in t for t in all_texts)
              and all('"capability"' not in t for t in (atext, btext, ltext))
              and all('"sig"' not in t for t in (atext, btext, ltext)))

        server.shutdown()
        server.server_close()

    failed = sum(1 for _, ok, _ in CASES if not ok)
    for name, ok, detail in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if not ok and detail else ""))
    print(f"\nT-141: {len(CASES) - failed}/{len(CASES)} ok; провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
