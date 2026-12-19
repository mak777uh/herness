"""T-406 (F-10) canonical byte boundary: JCS-like canonical JSON + LF for sealed digests.

Seal boundary: digest is always computed over canonical UTF-8 bytes with `\n` separators
(sorted keys, compact separators, ensure_ascii=False, no trailing newline). Transport (CRLF
checkout on Windows, editors) must not change the digest: re-normalize EOL to LF before
hashing/verifying. Noncanonical pretty-printed/CRLF variants hash to the same canonical bytes.
"""
from __future__ import annotations
import hashlib, json, re

_CRLF = re.compile(r"\r\n?")

def normalize_lf(text: str) -> str:
    """Transport → canonical EOL (LF). CRLF and lone CR become LF."""
    return _CRLF.sub("\n", text)

def normalize_lf_bytes(data: bytes) -> bytes:
    return normalize_lf(data.decode("utf-8")).encode("utf-8")

def canonical_bytes(value: object) -> bytes:
    """JCS-style canonical JSON (sorted keys, compact, UTF-8, LF). Raises on non-JSON values."""
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return normalize_lf(text).encode("utf-8")

def seal_digest(value: object) -> str:
    return "sha256:" + hashlib.sha256(canonical_bytes(value)).hexdigest()

def digest_transport_bytes(data: bytes) -> str:
    """Digest a JSON file whose EOL may be CRLF (transport) — normalize EOL then re-serialize
    canonically so transport whitespace/EOL does not change the seal digest."""
    try:
        value = json.loads(normalize_lf_bytes(data).decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        # non-JSON transport bytes: fall back to EOL-normalized bytes
        return "sha256:" + hashlib.sha256(normalize_lf_bytes(data)).hexdigest()
    return seal_digest(value)

def canonical_text(value: object) -> str:
    return canonical_bytes(value).decode("utf-8")
