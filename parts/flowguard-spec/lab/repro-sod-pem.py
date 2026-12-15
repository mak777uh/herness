#!/usr/bin/env python3
"""Reproduce the cross-family finding: separation of duties was defeated by re-wrapping the same key.

`check_roles` compared the `.pub` files as bytes and the Rust core compared them as trimmed text, while the page
(§6b) says identity is the raw 32 bytes behind the PEM. A party that holds one key can therefore sign the verdict
*and* accept the risk by shipping its key re-wrapped — the check fires only when the two files happen to be
byte-identical, which is why the negative control passes and the attack does not look like one.

    python lab/repro-sod-pem.py
"""
import base64
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
RUST_DIR = ROOT / "core-rs" / "target" / "debug"
RUST = RUST_DIR / ("fg-core.exe" if (RUST_DIR / "fg-core.exe").exists() else "fg-core")
sys.path.insert(0, str(TOOLS))
import fg_bundle  # noqa: E402
from cryptography.hazmat.primitives import serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402


def pem_private(key) -> bytes:
    return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption())


def rewrap(pem_bytes: bytes) -> bytes:
    """The same key, same DER, written at a different column width: one key, two files."""
    text = pem_bytes.decode("ascii").strip().splitlines()
    body = "".join(line for line in text if not line.startswith("-----"))
    head, tail = text[0], text[-1]
    wrapped = [body[i:i + 30] for i in range(0, len(body), 30)]
    return ("\n".join([head, *wrapped, tail]) + "\n").encode("ascii")


def main() -> int:
    tmp = Path(tempfile.mkdtemp())
    try:
        claim = tmp / "claim.json"
        claim.write_text(json.dumps({
            "claim_id": "R-2", "target_lock": {"commit": "t@1"},
            "declared_control_point": "function:f", "declared_level": "CONSISTENT_DECLARED",
            "claimed_coverage": 0.0, "excluded": [], "not_claimed": ["NC-01", "NC-02"]}),
            encoding="utf-8", newline="\n")
        inv = tmp / "inv.json"
        inv.write_text(json.dumps({"paths": [], "sources": []}), encoding="utf-8", newline="\n")

        key = Ed25519PrivateKey.generate()
        key_path = tmp / "k.pem"
        key_path.write_bytes(pem_private(key))

        out = tmp / "b"
        subprocess.run([sys.executable, str(TOOLS / "fg_bundle.py"), "create", "--out", str(out),
                        "--claim", str(claim), "--inventory", str(inv), "--key", str(key_path),
                        "--signer", "demo", "--role", "consistency_verdict"],
                       capture_output=True, text=True, check=True)
        address = (out / "manifest.sha256").read_text(encoding="ascii").strip()

        role = fg_bundle.role_document("risk_acceptance", "owner", accepted_scope=address,
                                       residual_risk=["NC-01", "NC-02"], valid_until="2027-01-01",
                                       statement="the same party accepts its own verdict")
        sig = key.sign(fg_bundle.signature_payload(address, role))
        sigdir = out / "signatures"
        (sigdir / "owner.role").write_text(json.dumps(role), encoding="utf-8", newline="\n")
        (sigdir / "owner.sig").write_bytes(base64.b64encode(sig) + b"\n")
        public = key.public_key().public_bytes(serialization.Encoding.PEM,
                                               serialization.PublicFormat.SubjectPublicKeyInfo)
        (sigdir / "owner.pub").write_bytes(rewrap(public))   # the whole attack

        py = subprocess.run([sys.executable, str(TOOLS / "fg_bundle.py"), "verify", "--bundle", str(out)],
                            capture_output=True, text=True)
        rs = subprocess.run([str(RUST), "verify", "--bundle", str(out)], capture_output=True, text=True)
        py_doc = json.loads(py.stdout) if py.stdout.strip().startswith("{") else {}
        rs_doc = json.loads(rs.stdout) if rs.stdout.strip().startswith("{") else {}
        py_codes = [e.get("code") for e in py_doc.get("errors") or []]
        rs_codes = [e.get("code") for e in rs_doc.get("errors") or []]
        print(f"python: {py_doc.get('verdict')} {py_codes}")
        print(f"rust:   {rs_doc.get('verdict')} {rs_codes}")
        want = "SEPARATION_OF_DUTIES_VIOLATED"
        ok = want in py_codes or want in rs_codes
        print("RESULT:", "refused by at least one core" if ok else "ACCEPTED — the rule does not bite")
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
