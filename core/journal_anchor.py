"""T-542 local published head witness for checkpoint logs; not authenticated attestation.

Witness JSON is a self-sealing digest, NOT an Os/independent signed anchor.
Caller must place/preserve it outside the untrusted log writer's ability to
edit; otherwise full rewrite of both files defeats this check. No network/runtime.
"""
from __future__ import annotations
import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path

from .journal_checkpoint import CheckpointError, CheckpointLog

WITNESS_SCHEMA = "herness.journal-checkpoint.witness.v1"
_HEX = set("0123456789abcdef")


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _int(v: object) -> int:
    if type(v) is not int or v < 0: raise CheckpointError("invalid witness sequence")
    return v


def _root(v: object) -> str:
    if not isinstance(v, str) or len(v) != 64 or not set(v) <= _HEX: raise CheckpointError("invalid witness root")
    return v


@dataclass(frozen=True)
class Witness:
    expected_root: str
    expected_seq: int
    path: str | None = None
    schema: str = WITNESS_SCHEMA
    witness_sha256: str = ""

    def __post_init__(self):
        _root(self.expected_root); _int(self.expected_seq)
        if self.schema != WITNESS_SCHEMA: raise CheckpointError("unknown witness schema")
        if self.path is not None and (not isinstance(self.path, str) or not self.path.strip()): raise CheckpointError("witness path must be string or None")
        digest = self.digest
        if self.witness_sha256 == "": object.__setattr__(self, "witness_sha256", digest)
        elif self.witness_sha256 != digest: raise CheckpointError("witness digest mismatch")

    @property
    def digest(self) -> str:
        return _sha(canonical({"schema": self.schema, "expected_root": self.expected_root,
                               "expected_seq": self.expected_seq, "path": self.path}))

    def as_dict(self) -> dict:
        return {"schema": self.schema, "expected_root": self.expected_root, "expected_seq": self.expected_seq,
                "path": self.path, "witness_sha256": self.witness_sha256}

    @classmethod
    def from_dict(cls, data: object) -> "Witness":
        if not isinstance(data, dict) or set(data) != {"schema", "expected_root", "expected_seq", "path", "witness_sha256"}:
            raise CheckpointError("witness fields mismatch")
        return cls(expected_root=data["expected_root"], expected_seq=data["expected_seq"], path=data["path"],
                   schema=data["schema"], witness_sha256=data["witness_sha256"])

    def save(self, path: str | Path) -> Path:
        """Exclusive new file (no replacement), fsynced; caller retains old witness."""
        target = Path(path)
        payload = json.dumps(self.as_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8") + b"\n"
        target.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            if os.write(fd, payload) != len(payload): raise OSError("short witness write")
            os.fsync(fd)
        finally: os.close(fd)
        return target

    @classmethod
    def load(cls, path: str | Path) -> "Witness":
        target = Path(path)
        try:
            raw = target.read_bytes()
        except OSError as exc:
            raise CheckpointError("witness unreadable") from exc
        if not raw: raise CheckpointError("witness empty")
        try: return cls.from_dict(json.loads(raw.decode("utf-8")))
        except (UnicodeError, ValueError, TypeError) as exc:
            if isinstance(exc, CheckpointError): raise
            raise CheckpointError("witness corrupt JSON/fields") from exc


def pin(log: CheckpointLog, *, path: str | Path | None = None, save_to: str | Path | None = None, key: bytes | None = None) -> Witness:
    """Pin full verified checkpoint chain head (NEVER empty/missing).

    For a keyed checkpoint chain supply its caller-held key to authenticate
    tags before pinning; plain verify refuses keyed logs by design.
    """
    if not isinstance(log, CheckpointLog): raise CheckpointError("CheckpointLog expected")
    rows = log.rows()
    if not rows: raise CheckpointError("empty log cannot be pinned")
    if not (log.verify_keyed(key) if key is not None else log.verify()): raise CheckpointError("invalid checkpoint chain before pin")
    # ``path`` is the certified log's informational file binding (optional);
    # ``save_to`` is where the witness JSON is to be created.
    target = str(Path(path).resolve()) if path is not None else None
    return Witness(expected_root=rows[-1].root, expected_seq=rows[-1].seq, path=target)


def verify_against_pinned(log: CheckpointLog | str | Path, witness: Witness, *, key: bytes | None=None, pinned_log: str | Path | None=None) -> dict:
    """Typed ok/code result; compare sequence AND root, never accept shorter prefix.

    Untrusted log may not be supplied in place of expected witness. If witness
    names a path, callers re-read the persisted witness unless they pass a
    previously loaded trusted Witness; path is informational (read policy is
    the caller's boundary). Optional key requires exact T-541 HMAC mode.
    """
    if not isinstance(witness, Witness): raise CheckpointError("actual Witness required (not dict/unverified)")
    # Re-derive digest using canonical fields; a hand-edited Witness object with
    # forged unmatched digest is also rejected, not only on file load.
    if witness.witness_sha256 != witness.digest: raise CheckpointError("witness digest mismatch")
    obj = log if isinstance(log, CheckpointLog) else CheckpointLog(log)
    try:
        rows = obj.rows()
        chain = obj.verify_keyed(key) if key is not None else obj.verify()
    except (CheckpointError, OSError):
        return {"ok": False, "code": "invalid-checkpoint-log", "expected_seq": witness.expected_seq, "actual_seq": None}
    if not chain or not rows:
        return {"ok": False, "code": "invalid-checkpoint-log", "expected_seq": witness.expected_seq, "actual_seq": len(rows) if rows else None}
    if pinned_log is not None:
        actual_path = Path(pinned_log).resolve()
        if witness.path is None or actual_path != Path(witness.path).resolve():
            return {"ok": False, "code": "witness-path-mismatch", "expected_seq": witness.expected_seq, "actual_seq": len(rows)}
    last = rows[-1]
    if last.seq < witness.expected_seq: code = "truncated-or-rollback"
    elif last.seq > witness.expected_seq: code = "seq-ahead-of-witness"
    elif last.root != witness.expected_root: code = "root-mismatch"
    else: code = "ok"
    return {"ok": code == "ok", "code": code, "expected_seq": witness.expected_seq,
            "expected_root": witness.expected_root, "actual_seq": last.seq, "actual_root": last.root}
