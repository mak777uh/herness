"""T-518 lead slice from handoff P0: deterministic secret-canary detector for egress payloads.

Before any provider/web request body leaves, scan it for registered canary tokens (e.g.
env secret values or planted markers). Pure helper: no I/O, no network, no logging of
the secret itself (only hash/name in reports).
"""
from __future__ import annotations
import hashlib, re, json
from dataclasses import dataclass, field

PLACEHOLDER = "[REDACTED_CANARY]"

@dataclass(frozen=True)
class Canary:
    name: str
    value: str

@dataclass
class CanaryReport:
    clean: bool
    hits: list[str] = field(default_factory=list)
    redacted: str = ""
    def to_dict(self) -> dict:
        return {"clean": self.clean, "hits": list(self.hits)}

class CanaryError(ValueError): pass

class CanaryScanner:
    def __init__(self, canaries: list[Canary] | None = None, *, min_len: int = 6):
        if min_len < 4: raise CanaryError("min_len too small")
        self._items: list[tuple[str, str]] = []
        for c in canaries or []:
            if not isinstance(c.value, str) or len(c.value) < min_len:
                raise CanaryError(f"canary {c.name!r} value too short/empty (min_len={min_len})")
            self._items.append((c.name, c.value))

    def scan(self, payload: str | bytes) -> list[str]:
        text = payload.decode("utf-8", errors="replace") if isinstance(payload, (bytes, bytearray)) else str(payload)
        return [name for name, value in self._items if value in text]

    def scan_dict(self, obj) -> list[str]:
        """Scan structured payload keys+values recursively (JSON-serializable)."""
        try: text = json.dumps(obj, ensure_ascii=False, sort_keys=True)
        except (TypeError, ValueError, RecursionError): raise CanaryError("payload not JSON-serializable")
        return self.scan(text)

    def redact(self, payload: str | bytes) -> tuple[str, list[str]]:
        text = payload.decode("utf-8", errors="replace") if isinstance(payload, (bytes, bytearray)) else str(payload)
        hits = []
        for name, value in self._items:
            if value in text:
                hits.append(name); text = text.replace(value, PLACEHOLDER)
        return text, hits

    def guard(self, payload: str | bytes) -> CanaryReport:
        text = payload.decode("utf-8", errors="replace") if isinstance(payload, (bytes, bytearray)) else str(payload)
        hits = self.scan(text)
        if not hits: return CanaryReport(True, [], text)
        red, _ = self.redact(text)
        return CanaryReport(False, hits, red)

    def fingerprint(self) -> str:
        return hashlib.sha256("|".join(sorted(n for n,_ in self._items)).encode()).hexdigest()
