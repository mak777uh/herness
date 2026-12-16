"""T-142: honest citizen-cell law→software bridge R3/R4 pilot.

Один гражданин-ячейка (`citizen:pilot`): anchored lexspec atoms + pinned nomos
procedure module + norms_pipeline 6 шагов + bridge_contract A_peer⊆G_self →
policy bundle + generated read-only bridge/tests + evidence/deed. Read-only,
temp only; T-141 provider/verifier используется для law stack/policy fail-closed.
Никаких союзов/family/domus/territory/country (Union — future T-146), никакой
legal validity/advice, никаких активных root/UI/state.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

from provider.crypto import sign_capability, key_to_hex  # noqa: E402
from provider.errors import ProviderError  # noqa: E402
from provider.server import create_provider_server  # noqa: E402

PILOT = ROOT / "pilot" / "citizen-cell"
NOT_CLAIMED = [
    "legal validity, correctness or fitness for any jurisdiction",
    "completeness of any law corpus",
    "cross-jurisdiction equivalence",
    "authority/adoption (nomos NC-13)",
    "semantic correspondence or 'spirit of the law'",
    "production/G1/owner acceptance or legal advice",
    "Union/family/territory/country semantics (future T-146)",
]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _canonical(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def _digest(value) -> str:
    return "sha256:" + hashlib.sha256(_canonical(value)).hexdigest()


def _bridge_wrapper(repo: Path) -> str:
    """Адаптер пилота: использует живой bin/bridge_contract.py без копирования кода;
    сужает словари RUNTIME_DELEGATED/REFUSED_LIVENESS до атомов пилота (read/search).
    """
    path = (repo / "bin" / "bridge_contract.py").resolve()
    return f'''"""T-142 pilot adapter: live bin/bridge_contract.py, filtered to pilot atoms."""
import importlib.util
import json
from pathlib import Path

_spec = importlib.util.spec_from_file_location("bridge_contract", r"{path}")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)


def _keep(contracts, dictionary):
    out = {{}}
    for (tool, aid), value in dictionary.items():
        contract = contracts.get(tool)
        if contract and any(str(atom.get("id")) == aid for atom in contract.get("atoms", [])):
            out[(tool, aid)] = value
    return out


def check(root):
    contracts = json.loads((Path(root) / "lab/tools/contracts.json").read_text(encoding="utf-8"))
    return _mod.check(root, refused=_keep(contracts, _mod.REFUSED_LIVENESS),
                      delegated=_keep(contracts, _mod.RUNTIME_DELEGATED))
'''


def validate_lexspec(pilot: Path) -> dict:
    lex_tools = ROOT / "parts" / "lexspec" / "tools"
    if str(lex_tools) not in sys.path:
        sys.path.insert(0, str(lex_tools))
    import lexcheck  # type: ignore
    root = pilot / "law" / "lexspec"
    report = lexcheck.analyze_file(root / "citizen-access.lex.json", root=root)
    return {
        "verdict": report.get("verdict"),
        "coverage": report.get("coverage"),
        "atoms": report.get("atoms"),
        "findings": [f.get("code") for f in report.get("findings", [])][:20],
        "statement_sha256": _sha(root / "citizen-access.lex.json"),
        "corpus_sha256": _sha(root / "corpus" / "citizen-access-2026-12-16.txt"),
        "path": "pilot/citizen-cell/law/lexspec/citizen-access.lex.json",
    }


def run_norms(pilot: Path) -> dict:
    from bin import bridge_contract, norms_pipeline
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        shutil.copytree(pilot / "lab", root / "lab")
        (root / "bin").mkdir()
        (root / "docs").mkdir()
        (root / "bin" / "bridge_contract.py").write_text(_bridge_wrapper(ROOT), encoding="utf-8")
        text, problems = norms_pipeline.docs_text(root)
        if problems:
            raise RuntimeError("norms docs: " + "; ".join(problems[:5]))
        (root / "docs" / "NORMS-PIPELINE.md").write_text(text, encoding="utf-8")
        rc, norm_problems, info = norms_pipeline.check(root)
        # Прямой bridge_contract.check с отфильтрованными словарями (для counters/ports).
        contracts = json.loads((root / "lab" / "tools" / "contracts.json").read_text(encoding="utf-8"))
        def keep(d):
            return {k: v for k, v in d.items()
                    if k[0] in contracts and any(str(a.get("id")) == k[1] for a in contracts[k[0]].get("atoms", []))}
        brc, bridge_problems, bridge_info = bridge_contract.check(
            root, refused=keep(bridge_contract.REFUSED_LIVENESS),
            delegated=keep(bridge_contract.RUNTIME_DELEGATED))
        if rc != 0 or brc != 0:
            raise RuntimeError("norms/bridge pilot RED: " + "; ".join((norm_problems + bridge_problems)[:8]))
        return {
            "norms_rc": rc,
            "norms_six_steps_ok": True,
            "sources": info.get("sources"),
            "rules": info.get("rules"),
            "edges": info.get("edges"),
            "refusals": info.get("refusals"),
            "bridge_contract_rc": brc,
            "ports": bridge_info.get("ports"),
            "coverage": bridge_info.get("counters"),
            "atoms_total": bridge_info.get("atoms_total"),
            "failed_problems": [],
        }


def _write_keys(td: Path):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    owner = Ed25519PrivateKey.generate()
    provider = Ed25519PrivateKey.generate()
    (td / "owner.pub").write_text(key_to_hex(owner.public_key()) + "\n", encoding="utf-8")
    (td / "provider.key").write_text(key_to_hex(provider) + "\n", encoding="utf-8")
    return owner, key_to_hex(owner.public_key())


def _http(opener, base: str, method: str, path: str, body=None, capability=None):
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    request = urllib.request.Request(base + path, data=data, method=method)
    if data is not None:
        request.add_header("Content-Type", "application/json")
    if capability is not None:
        import base64
        raw = json.dumps(capability, ensure_ascii=False).encode("utf-8")
        request.add_header("X-Herness-Capability",
                           base64.urlsafe_b64encode(raw).decode("ascii").rstrip("="))
    try:
        with opener.open(request, timeout=30) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read().decode("utf-8"))


def provider_check(pilot: Path, work: Path) -> dict:
    """Запускает T-141 провайдер с pilot law root; проверяет allow и fail-closed."""
    law_root = work / "law-root"
    if law_root.exists():
        shutil.rmtree(law_root)
    shutil.copytree(pilot / "law" / "lexspec", law_root)
    # refused lexspec statement: mutation only in temp
    stmt = json.loads((law_root / "citizen-access.lex.json").read_text(encoding="utf-8"))
    stmt["id"] = "citizen-access-refused"
    stmt["atoms"][0]["anchor"]["span"] = "НЕТ ТАКОГО ТЕКСТА В КОРПУСЕ"
    (law_root / "refused.lex.json").write_text(
        json.dumps(stmt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    good_modules = ["ca-pipeda-4-10-2"]
    stacks = [
        {"id": "law:pilot", "cell_id": "citizen:pilot", "nomos": {"modules": good_modules},
         "lexspec": {"statement": "citizen-access.lex.json"},
         "allowed_actions": ["read", "search"], "resources": ["archive:citizen"], "liveness": ["cite"]},
        {"id": "law:conflict", "cell_id": "citizen:conflict",
         "nomos": {"modules": ["local-continue-processing", "model-consent-revocable"]},
         "lexspec": {"statement": "citizen-access.lex.json"},
         "allowed_actions": ["read"], "resources": ["archive:citizen"]},
        {"id": "law:undet", "cell_id": "citizen:undet",
         "nomos": {"modules": ["model-consent-revocable", "uk-gdpr-art-5-1-a"]},
         "lexspec": {"statement": "citizen-access.lex.json"},
         "allowed_actions": ["read"], "resources": ["archive:citizen"]},
        {"id": "law:gaps", "cell_id": "citizen:gaps",
         "nomos": {"modules": ["ca-pipeda-4-10"]},
         "lexspec": {"statement": "citizen-access.lex.json"},
         "allowed_actions": ["read"], "resources": ["archive:citizen"]},
        {"id": "law:live", "cell_id": "citizen:live", "nomos": {"modules": good_modules},
         "lexspec": {"statement": "citizen-access.lex.json"},
         "allowed_actions": ["read"], "resources": ["archive:citizen"], "liveness": ["cite"]},
        {"id": "law:lexrefused", "cell_id": "citizen:lexrefused", "nomos": {"modules": good_modules},
         "lexspec": {"statement": "refused.lex.json"},
         "allowed_actions": ["read"], "resources": ["archive:citizen"]},
    ]
    cells = [{"id": s["cell_id"], "kind": "citizen", "parent": None, "law_stack_id": s["id"]}
             for s in stacks]
    (work / "stacks.json").write_text(json.dumps({"schema": "herness.law-stacks.v1", "stacks": stacks},
                                                 ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (work / "cells.json").write_text(json.dumps({"schema": "herness.cells.v1", "cells": cells},
                                                ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    owner, owner_hex = _write_keys(work)
    server = create_provider_server(work / "cells.json", work / "stacks.json",
                                    work / "owner.pub", work / "provider.key",
                                    parts_root=ROOT / "parts", lexspec_root=law_root, port=0)
    import threading
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    provider = server.provider
    base = f"http://127.0.0.1:{server.server_address[1]}"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    now = time.time()

    def cap(cell, resource, action="herness.policy.evaluate"):
        digest = provider.cells[cell]["law_stack_digest"]
        claims = {"schema": "herness.capability.v1", "cap_id": f"cap-{cell}",
                  "issuer": "owner:" + owner_hex, "subject": "agent:main",
                  "cell_id": cell, "aud": provider.node_id, "action": action,
                  "resource": resource, "law_stack_digest": digest,
                  "iat": now - 5, "exp": now + 3600, "nonce": "pilot-1"}
        return sign_capability(claims, owner)

    def policy(cell, action, resource="archive:citizen"):
        body = {"cell": cell, "subject": "agent:main", "action": action,
                "resource": resource,
                "law_stack_digest": provider.cells[cell]["law_stack_digest"],
                "capability": cap(cell, resource), "dry_run": True}
        return _http(opener, base, "POST", "/v1/policy/evaluate", body=body)

    try:
        manifest_status, manifest = _http(opener, base, "GET", "/.well-known/herness-provider")
        positive = {}
        for action in ("read", "search", "write", "cite"):
            status, payload = policy("citizen:pilot", action)
            positive[action] = {"status": status, "decision": payload.get("decision"),
                                "refusal_codes": payload.get("refusal_codes")}
        negatives = {}
        for cell, action in (("citizen:conflict", "read"), ("citizen:undet", "read"),
                             ("citizen:gaps", "read"), ("citizen:live", "cite"),
                             ("citizen:lexrefused", "read")):
            status, payload = policy(cell, action)
            negatives[cell] = {"status": status, "decision": payload.get("decision"),
                               "refusal_codes": payload.get("refusal_codes", [])}
        law_digest = provider.cells["citizen:pilot"]["law_stack_digest"]
        expected = {
            "citizen:pilot": {"read": "allow", "search": "allow", "write": "deny", "cite": "deny"},
            "citizen:conflict": {"read": "deny", "code": "LAW_CONFLICT"},
            "citizen:undet": {"read": "deny", "code": "LAW_UNDETERMINED"},
            "citizen:gaps": {"read": "deny", "code": "UNCOVERED-ATOM"},
            "citizen:live": {"cite": "deny", "code": "NOT-TRANSLATABLE-LIVENESS"},
            "citizen:lexrefused": {"read": "deny", "code": "LEXSPEC_REFUSED"},
        }
        ok = manifest_status == 200 and manifest.get("schema") == "herness.provider.v1"
        ok = ok and all(positive[a]["status"] == 200 and positive[a]["decision"] == expected["citizen:pilot"][a]
                        for a in ("read", "search", "write", "cite"))
        ok = ok and "LAW_CONFLICT" in negatives["citizen:conflict"]["refusal_codes"]
        ok = ok and "LAW_UNDETERMINED" in negatives["citizen:undet"]["refusal_codes"]
        ok = ok and "UNCOVERED-ATOM" in negatives["citizen:gaps"]["refusal_codes"]
        ok = ok and "NOT-TRANSLATABLE-LIVENESS" in negatives["citizen:live"]["refusal_codes"]
        ok = ok and "LEXSPEC_REFUSED" in negatives["citizen:lexrefused"]["refusal_codes"]
        return {"ok": bool(ok), "manifest_schema": manifest.get("schema"),
                "law_stack_digest": law_digest, "positive": positive,
                "negatives": negatives, "expected": expected,
                "cell_kind": provider.cells["citizen:pilot"]["kind"]}
    finally:
        server.shutdown()
        server.server_close()


def negative_bridge_contract(pilot: Path) -> dict:
    """Фейл-клоуз проверки: убрать allow-правило → bridge contract RED/UNCOVERED."""
    from bin import bridge_contract, norms_pipeline
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        shutil.copytree(pilot / "lab", root / "lab")
        policy = json.loads((root / "lab" / "tools" / "policy.json").read_text(encoding="utf-8"))
        policy["rules"] = [r for r in policy["rules"] if r.get("id") != "read-allow"]
        (root / "lab" / "tools" / "policy.json").write_text(
            json.dumps(policy, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        contracts = json.loads((root / "lab" / "tools" / "contracts.json").read_text(encoding="utf-8"))
        def keep(d):
            return {k: v for k, v in d.items()
                    if k[0] in contracts and any(str(a.get("id")) == k[1] for a in contracts[k[0]].get("atoms", []))}
        rc, problems, _info = bridge_contract.check(
            root, refused=keep(bridge_contract.REFUSED_LIVENESS),
            delegated=keep(bridge_contract.RUNTIME_DELEGATED))
        return {"rc": rc, "fail_closed": rc != 0 and any("UNCOVERED-ATOM" in p for p in problems),
                "sample_problem": next((p for p in problems if "UNCOVERED-ATOM" in p), "")}


def generate(pilot: Path, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    (out / "evidence").mkdir(exist_ok=True)
    lex = validate_lexspec(pilot)
    if lex["verdict"] != "CHECKED_ANCHORED":
        raise RuntimeError(f"pilot lexspec не CHECKED_ANCHORED: {lex['verdict']}")
    norms = run_norms(pilot)
    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        provider = provider_check(pilot, work)
        if not provider["ok"]:
            raise RuntimeError("provider positive/negative проверки не прошли")
    neg_bridge = negative_bridge_contract(pilot)
    if not neg_bridge["fail_closed"]:
        raise RuntimeError("bridge_contract negative не fail-closed")
    policy = json.loads((pilot / "lab" / "tools" / "policy.json").read_text(encoding="utf-8"))
    contracts = json.loads((pilot / "lab" / "tools" / "contracts.json").read_text(encoding="utf-8"))
    allowed_actions = ["read", "search"]
    resources = ["archive:citizen"]
    law_summary = {
        "engine": "nomos+lexspec (pinned parts)",
        "nomos": {"modules": ["ca-pipeda-4-10-2"], "verdict": "COMPATIBLE", "gaps": 0},
        "lexspec": {"statement": "citizen-access.lex.json", "verdict": lex["verdict"],
                    "coverage": lex["coverage"], "anchors": lex["atoms"]},
        "law_stack_digest": provider["law_stack_digest"],
    }
    bundle = {
        "schema": "herness.policy-bundle.v1",
        "pilot": "citizen-cell",
        "cell_id": "citizen:pilot",
        "cell_kind": "citizen",
        "read_only": True,
        "law_stack": law_summary,
        "allowed_actions": allowed_actions,
        "resources": resources,
        "policy_rules": policy["rules"],
        "contracts": contracts,
        "refusals": [{"tool": "read", "atom": "a2", "code": "NOT-TRANSLATABLE-LIVENESS",
                      "finding": "F-0095", "reason": "positive obligation/liveness не переводится в allow/deny"}],
        "norms_pipeline": norms,
        "bridge_contract": {"rc": norms["bridge_contract_rc"], "ports": norms["ports"],
                            "coverage": norms["coverage"], "failed_closed_negative": neg_bridge},
        "provider": {"schema": "herness.provider.v1", "positive": provider["positive"],
                     "negatives": provider["negatives"], "law_stack_digest": provider["law_stack_digest"]},
        "not_claimed": NOT_CLAIMED,
    }
    bundle_digest = _digest(bundle)
    bundle["policy_digest"] = bundle_digest
    (out / "policy-bundle.json").write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + "\n",
                                            encoding="utf-8")
    bridge_source = '''#!/usr/bin/env python3
"""Generated read-only bridge for citizen:pilot (T-142).

Читает только policy-bundle.json рядом; никаких записей/shell/сети; не legal advice.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path

BUNDLE_PATH = Path(__file__).with_name("policy-bundle.json")


def load_bundle() -> dict:
    return json.loads(BUNDLE_PATH.read_text(encoding="utf-8"))


def decide(subject: str, action: str, resource: str) -> dict:
    bundle = load_bundle()
    if subject != "agent:main":
        return {"decision": "deny", "refusal_codes": ["SUBJECT_NOT_ALLOWED"], "read_only": True}
    if action not in bundle.get("allowed_actions", []):
        code = "NOT-TRANSLATABLE-LIVENESS" if action == "cite" else "ACTION_NOT_ALLOWED"
        return {"decision": "deny", "refusal_codes": [code], "read_only": True}
    if resource not in bundle.get("resources", []):
        return {"decision": "deny", "refusal_codes": ["RESOURCE_NOT_ALLOWED"], "read_only": True}
    return {"decision": "allow", "refusal_codes": [], "read_only": True,
            "policy_digest": bundle.get("policy_digest"),
            "law_stack_digest": (bundle.get("law_stack") or {}).get("law_stack_digest")}


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 4:
        raise SystemExit("usage: read_only_bridge.py SUBJECT ACTION RESOURCE")
    print(json.dumps(decide(sys.argv[1], sys.argv[2], sys.argv[3]), ensure_ascii=False))
'''
    (out / "read_only_bridge.py").write_text(bridge_source, encoding="utf-8")
    bridge_digest = _sha(out / "read_only_bridge.py")
    test_source = '''#!/usr/bin/env python3
"""Generated tests for read-only bridge (T-142); temp/read-only."""
from read_only_bridge import decide

CASES = [
    (("agent:main", "read", "archive:citizen"), "allow", []),
    (("agent:main", "search", "archive:citizen"), "allow", []),
    (("agent:main", "write", "archive:citizen"), "deny", ["ACTION_NOT_ALLOWED"]),
    (("agent:main", "cite", "archive:citizen"), "deny", ["NOT-TRANSLATABLE-LIVENESS"]),
    (("agent:main", "read", "archive:other"), "deny", ["RESOURCE_NOT_ALLOWED"]),
    (("agent:other", "read", "archive:citizen"), "deny", ["SUBJECT_NOT_ALLOWED"]),
]
failed = 0
for (subject, action, resource), decision, codes in CASES:
    got = decide(subject, action, resource)
    ok = got.get("decision") == decision and got.get("refusal_codes") == codes and got.get("read_only") is True
    print(("ok " if ok else "FAIL ") + f"{subject} {action} {resource} -> {got.get('decision')}")
    failed += 0 if ok else 1
print(f"T-142 generated bridge: {len(CASES) - failed}/{len(CASES)} ok")
raise SystemExit(0 if failed == 0 else 1)
'''
    (out / "test_read_only_bridge.py").write_text(test_source, encoding="utf-8")
    test_digest = _sha(out / "test_read_only_bridge.py")
    deed = {
        "schema": "herness.pilot-deed.v1",
        "pilot": "citizen-cell",
        "cell_id": "citizen:pilot",
        "cell_kind": "citizen",
        "law_stack_digest": provider["law_stack_digest"],
        "policy_bundle_digest": bundle_digest,
        "bridge_sha256": "sha256:" + bridge_digest,
        "bridge_test_sha256": "sha256:" + test_digest,
        "lexspec": lex,
        "nomos": law_summary["nomos"],
        "norms_pipeline": {k: norms[k] for k in ("norms_rc", "norms_six_steps_ok", "sources", "rules",
                                                 "edges", "refusals", "bridge_contract_rc")},
        "bridge_contract": {"ports": norms["ports"], "coverage": norms["coverage"],
                            "negative": neg_bridge},
        "provider_checks": {"positive": provider["positive"], "negatives": provider["negatives"]},
        "not_claimed": NOT_CLAIMED,
        "signed": False,
        "signature": None,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "boundary": "read-only pilot; temp; no active root/UI/state; deed unsigned; T-143 external verify later",
    }
    (out / "evidence" / "deed.json").write_text(json.dumps(deed, ensure_ascii=False, indent=2) + "\n",
                                                encoding="utf-8")
    summary = {
        "ok": True, "pilot": "citizen-cell", "cell_id": "citizen:pilot",
        "lexspec": lex, "norms_pipeline": norms, "provider_ok": provider["ok"],
        "policy_digest": bundle_digest, "bridge_sha256": "sha256:" + bridge_digest,
        "deed": str(out / "evidence" / "deed.json"),
        "not_claimed": NOT_CLAIMED,
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="T-142 citizen-cell law→bridge pilot (read-only/temp)")
    parser.add_argument("--pilot", default=str(PILOT))
    parser.add_argument("--out", default="")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    pilot = Path(args.pilot).resolve()
    out = Path(args.out).resolve() if args.out else None
    try:
        if out is None:
            with tempfile.TemporaryDirectory() as td:
                summary = generate(pilot, Path(td))
        else:
            summary = generate(pilot, out)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    except (ProviderError, RuntimeError, OSError, ValueError) as error:
        print(f"REFUSED/FAIL: {type(error).__name__}: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
