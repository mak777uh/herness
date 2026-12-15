#!/usr/bin/env python3
"""E-M86 — the fixture page against the two cores, on the four rules external audit M8 named.

`fixtures/sample-bundle/README.md` is normative for anyone rebuilding a verifier, and audit M8 found that at
least two of its promises were not in the code. A page stricter than the reference implementation is worse than
a vague one: a conforming third party rejects bundles we accept.

Each case here is built from a *freshly signed* bundle, because a role check sits behind a valid signature. A
mutation that is not re-signed fails at the signature and says nothing about the check it is named for — the
"test of a check that never runs" this repository keeps finding.

    python lab/e-m86-run.py

Exit 0 only when the control is accepted by both cores and all four defects are refused by both, with the code
pre-registered for them in `lab/experiments/E-M86-fixture-contract.md`.
"""
from __future__ import annotations

import base64
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
RUNNERS = ROOT / "lab"
RUST_DIR = ROOT / "core-rs" / "target" / "debug"
RUST = RUST_DIR / ("fg-core.exe" if (RUST_DIR / "fg-core.exe").exists() else "fg-core")

sys.path.insert(0, str(TOOLS))
import fg_bundle  # noqa: E402


def _load_rebuild():
    spec = importlib.util.spec_from_file_location("rebuild_sample", RUNNERS / "rebuild-sample-bundle.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def address_of(bundle: dict) -> str:
    return fg_bundle.canon(bundle) and __import__("hashlib").sha256(fg_bundle.canon(bundle)).hexdigest()


def sign_owner(out: Path, address: str, role: dict, key) -> None:
    """Sign a role document that is deliberately wrong, so the role check is reached rather than the signature."""
    (out / "signatures" / "owner.role").write_text(json.dumps(role), encoding="utf-8")
    (out / "signatures" / "owner.sig").write_bytes(
        base64.b64encode(key.sign(fg_bundle.signature_payload(address, role))) + b"\n")


def rewrite_address(out: Path, bundle: dict) -> str:
    """After editing bundle.json the artifact needs a new address; without this the case would fail at the
    address and never reach the rule under test."""
    import hashlib
    address = hashlib.sha256(fg_bundle.canon(bundle)).hexdigest()
    (out / "manifest.sha256").write_text(address + "\n", encoding="ascii")
    return address


def run(path: Path):
    """(verdict, codes) from each core, asked the same question."""
    pub = path / "signatures"
    trusted = [str(pub / "demo.pub"), str(pub / "owner.pub")]
    py = subprocess.run([sys.executable, str(TOOLS / "fg_bundle.py"), "verify", "--bundle", str(path),
                         "--trusted-keys", *trusted], capture_output=True, text=True)
    rs = subprocess.run([str(RUST), "verify", "--bundle", str(path), "--trusted-keys", *trusted],
                        capture_output=True, text=True) if RUST.exists() else None
    return _parse(py.stdout), (_parse(rs.stdout) if rs else (None, []))


def _parse(stdout: str):
    try:
        doc = json.loads(stdout)
    except Exception:  # noqa: BLE001
        return None, []
    return doc.get("verdict"), [e.get("code") for e in (doc.get("errors") or [])]


def main() -> int:
    if not RUST.exists():
        print(f"the Rust core is not built at {RUST}: run `cargo build` in core-rs/")
        print("RESULT: FAIL (a differential cannot be skipped into a pass)")
        return 1

    rebuild = _load_rebuild()
    cases = []

    counter = {"n": 0}

    def fresh(tmp: Path):
        counter["n"] += 1
        work = tmp / f"work{counter['n']}"
        work.mkdir()
        return rebuild.rebuild(work, keep_keys=True)

    # control
    tmp = Path(tempfile.mkdtemp())
    out, addr, keys = fresh(tmp)
    cases.append(("control: rebuilt and signed", "SIGNED_AND_CONSISTENT", None, out, None, keys))
    shutil.copytree(out, tmp / "ctrl")
    control = tmp / "ctrl"

    # issuer disagrees with the file stem
    out, addr, keys = fresh(tmp)
    role = json.loads((out / "signatures" / "owner.role").read_text(encoding="utf-8"))
    role["issuer"] = "someone"
    sign_owner(out, addr, role, keys["owner"])
    cases.append(("issuer disagrees with the file stem", "INVALID", "SIGNATURE_ROLE_UNKNOWN", out, None, keys))

    # a key §8 does not list for the role
    out, addr, keys = fresh(tmp)
    role = json.loads((out / "signatures" / "owner.role").read_text(encoding="utf-8"))
    role["god_mode"] = True
    sign_owner(out, addr, role, keys["owner"])
    cases.append(("role carries a key §8 does not list", "INVALID", "REPORT_BUNDLE_INCONSISTENT", out, None, keys))

    # residual_risk is a strict subset of not_claimed
    out, addr, keys = fresh(tmp)
    role = json.loads((out / "signatures" / "owner.role").read_text(encoding="utf-8"))
    role["residual_risk"] = ["NC-01"]
    sign_owner(out, addr, role, keys["owner"])
    cases.append(("residual_risk drops a non-claim", "INVALID", "RISK_ACCEPTANCE_INCOMPLETE", out, None, keys))

    # declared object size is a lie
    out, addr, keys = fresh(tmp)
    bundle = json.loads((out / "bundle.json").read_text(encoding="utf-8"))
    digest = next(iter(bundle["objects"]))
    bundle["objects"][digest]["bytes"] = bundle["objects"][digest]["bytes"] + 1
    (out / "bundle.json").write_text(json.dumps(bundle, indent=1, ensure_ascii=False), encoding="utf-8")
    new_addr = rewrite_address(out, bundle)
    for signer, role_name in (("demo", "consistency_verdict"), ("owner", "risk_acceptance")):
        path = out / "signatures" / f"{signer}.role"
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["accepted_scope"] = new_addr if role_name == "risk_acceptance" else doc.get("accepted_scope")
        (path / "..").resolve()
        path.write_text(json.dumps(doc), encoding="utf-8")
        (out / "signatures" / f"{signer}.sig").write_bytes(
            base64.b64encode(keys[signer].sign(fg_bundle.signature_payload(new_addr, doc))) + b"\n")
    cases.append(("declared object size is a lie", "INVALID", "REPORT_BUNDLE_INCONSISTENT", out, None, keys))

    print(f"{'case':40} {'python':34} {'rust':34} ok")
    bad = 0
    for label, want_verdict, want_code, path, _, _keys in cases:
        (py_v, py_c), (rs_v, rs_c) = run(path)
        py_code = py_c[0] if py_c else "-"
        rs_code = rs_c[0] if rs_c else "-"
        # a verdict alone cannot tell a right refusal from a wrong one: the code is the claim
        ok = (py_v == want_verdict and rs_v == want_verdict
              and (want_code is None or (want_code in py_c and want_code in rs_c)))
        bad += 0 if ok else 1
        print(f"{label:40} {str(py_v) + ' / ' + str(py_code):34} {str(rs_v) + ' / ' + str(rs_code):34} {ok}")
        if not ok:
            print(f"    expected {want_verdict} / {want_code} in both; python {py_v} {py_c}, rust {rs_v} {rs_c}")

    # the control is checked last, on its own copy, so a failure above cannot be blamed on the control
    (py_v, py_c), (rs_v, rs_c) = run(control)
    ok = py_v == rs_v == "SIGNED_AND_CONSISTENT"
    bad += 0 if ok else 1
    print(f"{'control (re-checked)':40} {str(py_v):34} {str(rs_v):34} {ok}")

    print(f"\ncases: {len(cases) + 1}, mismatches: {bad}")
    print("RESULT:", "PASS" if not bad else "FAIL")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
