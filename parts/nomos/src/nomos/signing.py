"""Signed manifests and offline verification.

The signature is over the canonical bytes of the payload, produced and checked by
the Rust core (`ed25519-dalek`). Python builds the payload and drives the binary;
it deliberately does not reimplement Ed25519 — a second crypto implementation is a
second place to be wrong, with worse consequences than a second parser.

A manifest answers one question: *is this registry the one that was signed, and by
which key?* It does not answer "is the law just", and it does not replace the
digest: the digest is the content, the signature is the claim about it.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from .store import ROOT, Registry

MANIFEST_SCHEMA = "nomos.manifest/1"


class SigningError(RuntimeError):
    """The core binary is missing, or the signature does not verify."""


def core_binary() -> Path:
    override = os.environ.get("NOMOS_CORE")
    if override:
        path = Path(override)
        if path.exists():
            return path
        raise SigningError(f"NOMOS_CORE points at {path}, which does not exist")
    for candidate in (
        ROOT / "core" / "target" / "release" / "nomos-core",
        ROOT / "core" / "target" / "debug" / "nomos-core",
    ):
        for path in (candidate, candidate.with_suffix(".exe")):
            if path.exists():
                return path
    raise SigningError(
        "the Rust core is not built: run `cargo build --release --manifest-path core/Cargo.toml`"
    )


def _run(*args: str) -> subprocess.CompletedProcess:
    binary = core_binary()
    return subprocess.run([str(binary), *args], capture_output=True, text=True)


def keygen() -> dict:
    result = _run("keygen")
    if result.returncode != 0:
        raise SigningError(result.stderr.strip() or "keygen failed")
    return json.loads(result.stdout)


def sign_file(path: Path, seed_hex: str) -> str:
    result = _run("sign", seed_hex, str(path))
    if result.returncode != 0:
        raise SigningError(result.stderr.strip() or "signing failed")
    return result.stdout.strip()


def verify_file(path: Path, public_hex: str, signature_hex: str) -> bool:
    result = _run("verify", public_hex, str(path), signature_hex)
    return result.returncode == 0 and result.stdout.strip() == "ok"


def payload(registry: Registry | None = None) -> dict:
    registry = Registry.load() if registry is None else registry
    return {
        "schema": MANIFEST_SCHEMA,
        "digest": registry.digest,
        "modules": len(registry.modules),
        "atoms": sum(len(module.atoms) for module in registry.modules),
        "sources": len(registry.sources),
    }


def write_manifest(path: Path, seed_hex: str, public_hex: str, registry: Registry | None = None) -> dict:
    manifest = build_manifest(seed_hex, public_hex, registry)
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def build_manifest(seed_hex: str, public_hex: str, registry: Registry | None = None) -> dict:
    body = payload(registry)
    with _temp_json(body) as temporary:
        signature = sign_file(temporary, seed_hex)
    return {"payload": body, "public_key": public_hex, "signature": signature}


def verify_manifest(manifest: dict, registry: Registry | None = None) -> dict:
    """Recompute the payload from the corpus, compare, then verify the signature."""
    stored = manifest.get("payload", {})
    current = payload(registry)
    if stored != current:
        return {"ok": False, "reason": "the manifest does not match the current registry",
                "stored_digest": stored.get("digest"), "current_digest": current.get("digest")}
    with _temp_json(stored) as temporary:
        valid = verify_file(temporary, manifest.get("public_key", ""), manifest.get("signature", ""))
    if not valid:
        return {"ok": False, "reason": "the signature does not verify", "digest": current["digest"]}
    return {"ok": True, "digest": current["digest"], "modules": current["modules"]}


class _temp_json:
    def __init__(self, value: dict):
        self.value = value
        self.path: Path | None = None

    def __enter__(self) -> Path:
        import tempfile

        handle, name = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        self.path = Path(name)
        self.path.write_text(json.dumps(self.value, ensure_ascii=False), encoding="utf-8")
        return self.path

    def __exit__(self, *exc) -> None:
        if self.path and self.path.exists():
            self.path.unlink()


def find_manifest(path: Path | None = None) -> Path:
    return path or (ROOT / "registry" / "manifest.json")


def load_manifest(path: Path | None = None) -> dict:
    path = find_manifest(path)
    if not path.exists():
        raise SigningError(f"no manifest at {path}: run `nomos sign` first")
    return json.loads(path.read_text(encoding="utf-8"))
