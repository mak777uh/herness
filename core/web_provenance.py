"""T-459 / web_search Q14: provenance record + verification (pure, no network).

ProvenanceRecord captures where a fetched result came from and pins its bytes:
url, final_url, fetched_at (UTC ISO), sha256 of raw bytes, size, peer (IP),
redirect_chain, query_hash (sha256 of normalized query), engine, title?, plus
optional local raw_path reference ONLY with its digest (no file contents).

verify(record, raw_bytes, *, quote=None, allowed...): checks digest/size of raw
bytes and quote substring under normalized whitespace/HTML entities; returns
typed VerificationResult(ok, mismatches[code...]). A tampered record (edited
field after signing/hashing) or edited raw bytes produces typed mismatches.

Note: verification compares raw_bytes to record.sha256 directly; the record
itself can be tamper-evidenced by recomputing a self_digest over its canonical
fields (record.self_digest) — verify_record_integrity(record) detects edits.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SCHEMA = "herness.web-provenance.v1"
REDACT_KEYS = ("url", "final_url", "query_hash", "self_digest")
_WS = re.compile(r"\s+")


class ProvenanceError(ValueError):
    pass


@dataclass
class ProvenanceRecord:
    url: str
    final_url: str
    fetched_at: str
    sha256: str
    size: int
    peer: str = ""
    redirect_chain: list[str] = field(default_factory=list)
    query_hash: str = ""
    engine: str = ""
    raw_path: str = ""
    self_digest: str = ""
    schema: str = SCHEMA

    def _canonical(self) -> dict[str, Any]:
        return {"schema": self.schema, "url": self.url, "final_url": self.final_url,
                "fetched_at": self.fetched_at, "sha256": self.sha256, "size": self.size,
                "peer": self.peer, "redirect_chain": list(self.redirect_chain),
                "query_hash": self.query_hash, "engine": self.engine, "raw_path": self.raw_path}

    def compute_self_digest(self) -> str:
        data = json.dumps(self._canonical(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(data.encode("utf-8")).hexdigest()

    def as_dict(self) -> dict[str, Any]:
        out = self._canonical()
        out["self_digest"] = self.self_digest
        return out

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ProvenanceRecord":
        if not isinstance(data, dict) or data.get("schema") != SCHEMA:
            raise ProvenanceError("provenance record: wrong schema")
        try:
            rec = cls(url=str(data.get("url", "")), final_url=str(data.get("final_url", "")),
                      fetched_at=str(data.get("fetched_at", "")), sha256=str(data.get("sha256", "")),
                      size=int(data.get("size", -1)), peer=str(data.get("peer", "")),
                      redirect_chain=list(data.get("redirect_chain") or []),
                      query_hash=str(data.get("query_hash", "")), engine=str(data.get("engine", "")),
                      raw_path=str(data.get("raw_path", "")), self_digest=str(data.get("self_digest", "")))
        except (TypeError, ValueError) as exc:
            raise ProvenanceError(f"provenance record invalid: {exc}") from exc
        return rec


@dataclass
class VerificationResult:
    ok: bool
    mismatches: list[str] = field(default_factory=list)
    detail: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "mismatches": list(self.mismatches), "detail": dict(self.detail)}


def query_hash(query: str) -> str:
    norm = " ".join(str(query or "").strip().lower().split())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()


def sha256_bytes(raw: bytes | bytearray | memoryview) -> str:
    return hashlib.sha256(bytes(raw)).hexdigest()


def record_fetch(url: str, final_url: str, fetched_at: str, raw: bytes | bytearray,
                 *, peer: str = "", redirect_chain: list[str] | None = None,
                 query: str = "", engine: str = "", raw_path: str = "") -> ProvenanceRecord:
    """Create a signed ProvenanceRecord from fetched raw bytes (no I/O, no network)."""
    if not isinstance(raw, (bytes, bytearray, memoryview)):
        raise ProvenanceError("raw must be bytes")
    raw_b = bytes(raw)
    rec = ProvenanceRecord(
        url=str(url), final_url=str(final_url), fetched_at=str(fetched_at),
        sha256=sha256_bytes(raw_b), size=len(raw_b), peer=str(peer),
        redirect_chain=[str(x) for x in (redirect_chain or [])],
        query_hash=query_hash(query) if query else "", engine=str(engine), raw_path=str(raw_path or ""),
    )
    rec.self_digest = rec.compute_self_digest()
    return rec


def append_record(path: str | Path, record: ProvenanceRecord) -> None:
    """Append-only JSONL writer; refuses to append a record with a broken self_digest."""
    if record.self_digest != record.compute_self_digest():
        raise ProvenanceError("refuse to append record with mismatched self_digest")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record.as_dict(), ensure_ascii=False, sort_keys=True) + "\n")


def read_records(path: str | Path) -> list[ProvenanceRecord]:
    target = Path(path)
    if not target.exists():
        return []
    out: list[ProvenanceRecord] = []
    for lineno, line in enumerate(target.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            out.append(ProvenanceRecord.from_dict(json.loads(line)))
        except (json.JSONDecodeError, ProvenanceError) as exc:
            raise ProvenanceError(f"{target}:{lineno}: {exc}") from exc
    return out


def verify_record_integrity(record: ProvenanceRecord) -> VerificationResult:
    mism: list[str] = []
    if not record.fetched_at or not record.fetched_at.strip():
        mism.append("missing-fetched-at")
    if not re.fullmatch(r"[0-9a-f]{64}", record.sha256 or ""):
        mism.append("bad-sha256-format")
    if not isinstance(record.size, int) or record.size < 0:
        mism.append("bad-size")
    if not record.self_digest:
        mism.append("missing-self-digest")
    elif record.self_digest != record.compute_self_digest():
        mism.append("self-digest-mismatch")
    return VerificationResult(not mism, mism)


def _normalize_for_quote(text: str) -> str:
    value = html.unescape(text)
    value = value.replace("\x00", "").replace("<", " ").replace(">", " ")
    value = _WS.sub(" ", value).strip().lower()
    return value


def verify(record: ProvenanceRecord, raw_bytes: bytes | bytearray, *, quote: str | None = None,
           check_integrity: bool = True) -> VerificationResult:
    """Verify raw bytes against the record (digest, size) and optional quote substring.

    Typed mismatches: self-digest-mismatch, size-mismatch, sha256-mismatch,
    quote-not-found, quote-empty, bad-sha256-format, bad-size, missing-self-digest.
    """
    mism: list[str] = []
    if check_integrity:
        mism.extend(verify_record_integrity(record).mismatches)
    raw_b = bytes(raw_bytes) if isinstance(raw_bytes, (bytes, bytearray, memoryview)) else None
    if raw_b is None:
        return VerificationResult(False, ["raw-not-bytes"], {"quote_checked": False})
    if len(raw_b) != record.size:
        mism.append("size-mismatch")
    if sha256_bytes(raw_b) != record.sha256:
        mism.append("sha256-mismatch")
    quote_checked = False
    if quote is not None:
        if not str(quote).strip():
            mism.append("quote-empty")
        else:
            quote_checked = True
            text = raw_b.decode("utf-8", "replace")
            norm_text = _normalize_for_quote(text)
            norm_quote = _normalize_for_quote(str(quote))
            if norm_quote and norm_quote not in norm_text:
                mism.append("quote-not-found")
    # de-duplicate preserving order
    seen: set[str] = set(); ordered = []
    for m in mism:
        if m not in seen:
            seen.add(m); ordered.append(m)
    return VerificationResult(not ordered, ordered, {"quote_checked": quote_checked})
