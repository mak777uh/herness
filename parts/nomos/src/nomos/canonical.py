"""Canonical byte form and content addressing.

Identity rule (inherited from LexSpec and FlowGuard, see docs/insights/round-01):

* A module's ``digest`` is the SHA-256 of its canonical JSON bytes.
* Canonical JSON: UTF-8, keys sorted by Unicode code point at every depth, no
  insignificant whitespace, no NaN/Infinity, no ASCII escaping.
* The digest covers *everything* the author signed, anchors included. Re-anchoring
  a module therefore creates a new artifact rather than silently editing an old one.
* A second, narrower hash (``uid``) covers only the normative core, so the same
  norm expressed in two languages or re-anchored to a new official edition keeps
  one semantic identity. Translation invariance is a product feature, not a bug.

``canonical_bytes`` is a fixed point: ``canonical_bytes(json.loads(x)) == x`` for
canonical ``x``. That property is tested (``tests/test_canonical.py``).
"""

from __future__ import annotations

import hashlib
import json
from typing import Any


class CanonicalError(ValueError):
    """Raised when a value cannot be put into canonical form."""


def canonical_bytes(value: Any) -> bytes:
    """Return the canonical JSON encoding of ``value`` as UTF-8 bytes."""
    try:
        text = json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:  # pragma: no cover - defensive
        raise CanonicalError(str(exc)) from exc
    return text.encode("utf-8")


def canonical_text(value: Any) -> str:
    return canonical_bytes(value).decode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest(value: Any) -> str:
    """SHA-256 of the canonical bytes of ``value``."""
    return sha256_hex(canonical_bytes(value))


def short(value: str, length: int = 12) -> str:
    return value[:length]
