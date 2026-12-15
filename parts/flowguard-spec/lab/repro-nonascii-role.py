#!/usr/bin/env python3
"""Reproduce the cross-family finding: a non-ASCII role statement split the two cores.

Before the repair, `tools/fg_bundle.py` hashed the role document with `json.dumps` (ensure_ascii=True, and
`0.0` printed as `0.0`), while the page says §2's rule and `core-rs` follows it. A `risk_acceptance` whose
`statement` is Russian was therefore signed over one message and verified against another: the Python tool
accepted its own artifact and the Rust core refused it.

    python lab/repro-nonascii-role.py
"""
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


def pem(key) -> bytes:
    return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                             serialization.NoEncryption())


def main() -> int:
    tmp = Path(tempfile.mkdtemp())
    try:
        claim = tmp / "claim.json"
        claim.write_text(json.dumps({
            "claim_id": "R-1", "target_lock": {"commit": "t@1"},
            "declared_control_point": "function:f", "declared_level": "CONSISTENT_DECLARED",
            "claimed_coverage": 0.0, "excluded": [], "not_claimed": ["NC-01", "NC-02"]}),
            encoding="utf-8", newline="\n")
        inv = tmp / "inv.json"
        inv.write_text(json.dumps({"paths": [], "sources": []}), encoding="utf-8", newline="\n")

        key = Ed25519PrivateKey.generate()
        key_path = tmp / "k.pem"
        key_path.write_bytes(pem(key))

        out = tmp / "b"
        r = subprocess.run([sys.executable, str(TOOLS / "fg_bundle.py"), "create", "--out", str(out),
                            "--claim", str(claim), "--inventory", str(inv), "--key", str(key_path),
                            "--signer", "owner", "--role", "risk_acceptance",
                            "--valid-until", "2027-01-01",
                            "--statement", "Принято владельцем риска за период до 2027-01-01"],
                           capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stdout, r.stderr)
            return 1

        py = subprocess.run([sys.executable, str(TOOLS / "fg_bundle.py"), "verify", "--bundle", str(out)],
                            capture_output=True, text=True)
        rs = subprocess.run([str(RUST), "verify", "--bundle", str(out)], capture_output=True, text=True)
        py_v = json.loads(py.stdout).get("verdict") if py.stdout.strip().startswith("{") else "NO-JSON"
        rs_v = json.loads(rs.stdout).get("verdict") if rs.stdout.strip().startswith("{") else "NO-JSON"
        print(f"python: {py_v} (exit {py.returncode})")
        print(f"rust:   {rs_v} (exit {rs.returncode})")
        same = py_v == rs_v == "SIGNED_AND_CONSISTENT"
        print("RESULT:", "agree" if same else "DISAGREE")
        return 0 if same else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
