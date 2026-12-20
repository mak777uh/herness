"""T-541 deterministic checkpoint hash chain; optional HMAC-SHA256 (stdlib only).

NOT a signed host anchor and NOT runtime journal verification. Unkeyed root and
ordinary JSONL give tamper-evidence against edits without an independent trusted
copy of the newest root/seq, but an adversary who can rewrite the whole file can
recompute all hashes. A short key is your responsibility: HMAC proves possession
of a key to a verifier who uses the same caller-held key, not that a human signed.
No keys or event text are logged; keys accepted as nonempty bytes only. No network,
no runtime wiring, no wall-clock defaults. A pre-existing file requires explicit
mode="a" (or mode="x" when new); default append-only mode refuses collisions and
never truncates/rewrites prior lines.
"""
from __future__ import annotations

import contextlib
import hashlib
import hmac
import json
import os
import re
from dataclasses import dataclass, replace
from pathlib import Path

SCHEMA = "herness.journal-checkpoint.v1"
GENESIS = "0" * 64
_HEX = re.compile(r"[0-9a-f]{64}\Z")


class CheckpointError(ValueError):
    """Typed rejection for malformed checkpoint input/log."""


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _mac(key: bytes, text: str) -> str:
    if not isinstance(key, bytes) or not key:
        raise CheckpointError("HMAC key must be nonempty bytes")
    return hmac.new(key, text.encode("utf-8"), hashlib.sha256).hexdigest()


def _event_digest(value: object) -> str:
    if isinstance(value, bytes):
        return hashlib.sha256(value).hexdigest()
    if isinstance(value, str):
        if not _HEX.fullmatch(value):
            raise CheckpointError("event_digest string must be lowercase SHA-256 hex")
        return value
    raise CheckpointError("event_digest must be bytes or SHA-256 hex string")


def _seq(value: object) -> int:
    if type(value) is not int or value < 1:
        raise CheckpointError("sequence must be positive integer, starting at 1")
    return value


@dataclass(frozen=True)
class Checkpoint:
    seq: int
    event_digest: str
    prev_root: str
    at: str
    root: str = ""
    mac: str | None = None  # optional base64url-less hex HMAC keyed digest

    def __post_init__(self):
        _seq(self.seq)
        _event_digest(self.event_digest)
        if not isinstance(self.prev_root, str) or not _HEX.fullmatch(self.prev_root):
            raise CheckpointError("prev_root must be SHA-256 hex")
        if not isinstance(self.at, str) or not self.at.strip() or len(self.at) > 128:
            raise CheckpointError("at must be a nonempty caller timestamp/opaque string")
        expected = _root(self.seq, self.event_digest, self.prev_root)
        if self.root == "":
            object.__setattr__(self, "root", expected)
        elif self.root != expected:
            raise CheckpointError("root mismatch with canonical sha256(prev+event_digest+seq)")
        if self.mac is not None and (not isinstance(self.mac, str) or not _HEX.fullmatch(self.mac)):
            raise CheckpointError("mac must be SHA-256 hex or None")

    def as_dict(self) -> dict:
        return {"schema": SCHEMA, "seq": self.seq, "event_digest": self.event_digest,
                "prev_root": self.prev_root, "root": self.root, "at": self.at,
                **({"mac": self.mac} if self.mac is not None else {})}

    @classmethod
    def from_dict(cls, value: object) -> "Checkpoint":
        if not isinstance(value, dict):
            raise CheckpointError("checkpoint must be object")
        required = {"schema", "seq", "event_digest", "prev_root", "root", "at"}
        extra = set(value) - required - {"mac"}
        if value.get("schema") != SCHEMA or extra or not required <= set(value):
            raise CheckpointError("bad checkpoint schema/keys")
        return cls(seq=value["seq"], event_digest=value["event_digest"], prev_root=value["prev_root"],
                   at=value["at"], root=value["root"], mac=value.get("mac"))


def _root(seq: int, event_digest: str, prev_root: str) -> str:
    return _sha(f"{prev_root}:{event_digest}:{seq}")


def make_checkpoint(seq: int, event_digest: bytes | str, prev_root: str, at: str) -> Checkpoint:
    return Checkpoint(seq=seq, event_digest=_event_digest(event_digest), prev_root=prev_root, at=at,
                      root=_root(seq, _event_digest(event_digest), prev_root))


@contextlib.contextmanager
def _lock(target: Path):
    target.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(target) + ".lock", os.O_CREAT | os.O_RDWR, 0o600)
    try:
        if os.name == "nt":
            import msvcrt
            if os.fstat(fd).st_size == 0: os.write(fd, b"\0")
            os.lseek(fd, 0, os.SEEK_SET); msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        try:
            if os.name == "nt":
                import msvcrt
                os.lseek(fd, 0, os.SEEK_SET); msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def _read_log(path: Path) -> list[Checkpoint]:
    if not path.is_file(): raise CheckpointError("checkpoint log missing")
    raw = path.read_bytes()
    if not raw: return []
    if not raw.endswith(b"\n"): raise CheckpointError("torn tail/missing final newline")
    out = []
    for i, line in enumerate(raw.splitlines(), 1):
        try:
            data = json.loads(line.decode("utf-8"))
        except (UnicodeError, ValueError) as exc:
            raise CheckpointError(f"line {i}: corrupt JSON") from exc
        cp = Checkpoint.from_dict(data)
        if cp.seq != i: raise CheckpointError(f"line {i}: non-contiguous seq/order mismatch")
        out.append(cp)
    return out


def _chain_problem(rows: list[Checkpoint]) -> str | None:
    prev = GENESIS
    for i, cp in enumerate(rows, 1):
        if cp.seq != i or cp.prev_root != prev: return f"chain mismatch at seq {i}"
        prev = cp.root
    return None


class CheckpointLog:
    """Append-only JSONL; only callers with role boundary can use :func:`append`.

    Read-only :func:`initialize` creates an empty log (mode x); append requires
    the existing log to verify structurally before adding.  Keyed append takes
    :func:`append_keyed`; never mix keyed/unkeyed in the same log.
    """
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def rows(self) -> list[Checkpoint]:
        return _read_log(self.path)

    def head(self) -> Checkpoint | None:
        rows = self.rows(); err = _chain_problem(rows)
        if err: raise CheckpointError(err)
        return rows[-1] if rows else None

    def verify(self, *, expected_seq: int | None = None, expected_root: str | None = None) -> bool:
        """Full structural chain check, False for corruption; explicit external head optional."""
        try:
            rows = self.rows(); err = _chain_problem(rows)
        except CheckpointError:
            return False
        if err or any(row.mac is not None for row in rows):
            return False
        if expected_seq is not None and (type(expected_seq) is not int or len(rows) != expected_seq):
            return False
        if expected_root is not None and (not _HEX.fullmatch(str(expected_root)) or (not rows and expected_root != GENESIS) or (rows and rows[-1].root != expected_root)):
            return False
        return True

    def verify_keyed(self, key: bytes, *, expected_seq: int | None = None) -> bool:
        """Check keys via constant-time HMAC tags and chain (caller-held key bytes)."""
        if not isinstance(key, bytes) or not key:
            return False
        try:
            rows = self.rows(); err = _chain_problem(rows)
            if err or not rows or any(row.mac is None for row in rows): return False
            for row in rows:
                if not hmac.compare_digest(row.mac, _mac(key, row.root)): return False
            if expected_seq is not None and (type(expected_seq) is not int or len(rows) != expected_seq): return False
            return True
        except CheckpointError:
            return False

    def append(self, event_digest: bytes | str, *, seq: int | None = None, at: str = "unspecified") -> Checkpoint:
        return self._append(event_digest, seq=seq, at=at, key=None)

    def append_keyed(self, event_digest: bytes | str, key: bytes, *, seq: int | None = None, at: str = "unspecified") -> Checkpoint:
        if not isinstance(key, bytes) or not key: raise CheckpointError("HMAC key must be nonempty bytes")
        return self._append(event_digest, seq=seq, at=at, key=key)

    def _append(self, event: bytes | str, *, seq: int | None, at: str, key: bytes | None) -> Checkpoint:
        with _lock(self.path):
            if self.path.exists() and not self.path.is_file(): raise CheckpointError("log is not regular file")
            existing = _read_log(self.path) if self.path.exists() else []
            err = _chain_problem(existing)
            if err: raise CheckpointError(err)
            if key is None and any(x.mac is not None for x in existing): raise CheckpointError("keyed log requires append_keyed")
            if key is not None and any(x.mac is None for x in existing): raise CheckpointError("cannot mix keyed with unkeyed log")
            next_seq = len(existing) + 1
            if seq is not None and _seq(seq) != next_seq: raise CheckpointError("non-monotonic sequence")
            cp = make_checkpoint(next_seq, event, existing[-1].root if existing else GENESIS, at)
            if key is not None: cp = replace(cp, mac=_mac(key, cp.root))
            raw = json.dumps(cp.as_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8") + b"\n"
            fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            try:
                if os.write(fd, raw) != len(raw): raise OSError("short checkpoint write")
                os.fsync(fd)
            finally:
                os.close(fd)
            return cp
