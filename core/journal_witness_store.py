"""T-545 append-only external witness chain (local helper; no runtime/network).

Witness store must resolve outside the journal's parent directory and differ
from its file. That is a filesystem placement refusal (symlinks resolved, no
ACLs claim): a privileged writer able to rewrite both files can still bypass.
Witnesses are self-sealing and NOT signer-authenticated. Preserve a trusted
copy, or your own signed anchor, outside any untrusted writer's control.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from .journal_checkpoint import CheckpointError, CheckpointLog, GENESIS

SCHEMA = "herness.journal-checkpoint.witness-entry.v1"
_HEX = re.compile(r"[0-9a-f]{64}\Z")


class WitnessStoreError(CheckpointError):
    """Refused unsafe witness placement, invalid witness chain or mismatch."""


def _sha_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _entry_digest(body: dict) -> str:
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return _sha_text(raw)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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
        finally: os.close(fd)


def _read_rows(path: Path) -> list[dict]:
    try: raw = path.read_bytes()
    except OSError as exc: raise WitnessStoreError("witness log unreadable/missing") from exc
    if not raw or not raw.endswith(b"\n"): raise WitnessStoreError("witness missing/torn tail")
    rows = []
    for n, line in enumerate(raw.splitlines(), 1):
        try: row = json.loads(line.decode("utf-8"))
        except (ValueError, UnicodeError) as exc: raise WitnessStoreError(f"witness line {n}: invalid JSON") from exc
        if not isinstance(row, dict) or set(row) != {"schema", "root", "seq", "witness_seq", "at", "prev_digest", "digest"} or row.get("schema") != SCHEMA:
            raise WitnessStoreError(f"witness line {n}: field/schema mismatch")
        if type(row["seq"]) is not int or row["seq"] < 1 or type(row["witness_seq"]) is not int or row["witness_seq"] < 1: raise WitnessStoreError("witness invalid seq")
        if not isinstance(row["root"], str) or not _HEX.fullmatch(row["root"]): raise WitnessStoreError("witness invalid root")
        if not isinstance(row["prev_digest"], str) or not _HEX.fullmatch(row["prev_digest"]) or not isinstance(row["digest"], str) or not _HEX.fullmatch(row["digest"]):
            raise WitnessStoreError("witness invalid chain digest")
        if not isinstance(row["at"], str) or not row["at"].strip() or len(row["at"]) > 128: raise WitnessStoreError("witness invalid at")
        body = {k: v for k, v in row.items() if k != "digest"}
        if row["digest"] != _entry_digest(body): raise WitnessStoreError(f"witness line {n}: digest mismatch")
        rows.append(row)
    prev = GENESIS
    last_index = 0
    for n, row in enumerate(rows, 1):
        first = n == 1
        try: index = int(row["witness_seq"])
        except (ValueError, TypeError): index = -1
        if first and index != 1:
            raise WitnessStoreError("witness line 1: incorrect witness chain index")
        if index != last_index + 1:
            raise WitnessStoreError(f"witness line {n}: rollback/reorder/gap in witness chain")
        if row["seq"] < (rows[n - 2]["seq"] if n > 1 else 0) or row["prev_digest"] != prev:
            raise WitnessStoreError(f"witness line {n}: rollback/reorder/gap in witness chain")
        last_index = index
        prev = row["digest"]
    return rows


class WitnessStore:
    """Store placed OUTSIDE the journal directory; append/publish immutable prior lines.

    Path policy is resolved (non-strict realpath) at construction and on each
    operation. A symlink in witness path resolved back into journal dir fails.
    Appending existing witness path must be a regular non-symlink file. Lock is
    a sibling lock file, likewise committed to outside the journal directory.
    """
    def __init__(self, path: str | Path, journal_path: str | Path):
        self.path = Path(path); self.journal_path = Path(journal_path)
        self._guard()

    def _guard(self) -> None:
        journal = self.journal_path.resolve(strict=False)
        witness = self.path.resolve(strict=False)
        if witness == journal or witness.is_relative_to(journal.parent):
            raise WitnessStoreError("witness path must be outside journal directory and not equal journal")

    def rows(self) -> list[dict]:
        self._guard(); return _read_rows(self.path)

    def latest(self) -> dict | None:
        self._guard()
        if not self.path.exists(): return None
        rows = self.rows(); return rows[-1] if rows else None

    def publish(self, root: str, seq: int, *, at: str | None = None, expected_prev_digest: str | None = None, allow_repin: bool = False) -> dict:
        """Append next witness. Optional CAS on prior witness digest; at default trusted local UTC.

        By default checkpoint seq must strictly grow. An explicit ``allow_repin``
        adds a new witnessed root for a lower seq (owner-confirmed replacement),
        never mutates prior rows; do not enable on untrusted input automatically.
        """
        self._guard()
        if not isinstance(root, str) or not _HEX.fullmatch(root): raise WitnessStoreError("invalid checkpoint root")
        if type(seq) is not int or seq < 1: raise WitnessStoreError("journal checkpoint seq must be positive int")
        if at is None: at = _utc_now()
        if not isinstance(at, str) or not at.strip() or len(at) > 128: raise WitnessStoreError("invalid at")
        if expected_prev_digest is not None and (not isinstance(expected_prev_digest, str) or (expected_prev_digest != GENESIS and not _HEX.fullmatch(expected_prev_digest))): raise WitnessStoreError("invalid expected previous digest")
        if self.path.exists() and (self.path.is_symlink() or not self.path.is_file()): raise WitnessStoreError("witness path must be regular non-symlink file")
        with _lock(self.path):
            self._guard()
            rows = _read_rows(self.path) if self.path.exists() else []
            prev = rows[-1] if rows else None
            if allow_repin is not True and prev is not None and seq <= prev["seq"]: raise WitnessStoreError("journal checkpoint seq must grow above last witness (no rollback/duplicate)")
            witness_seq = prev["witness_seq"] + 1 if prev is not None else 1
            chain_prev = prev["digest"] if prev is not None else GENESIS
            if expected_prev_digest is not None and expected_prev_digest != chain_prev: raise WitnessStoreError("witness previous digest conflict")
            body = {"schema": SCHEMA, "root": root, "seq": seq, "at": at, "prev_digest": chain_prev, "witness_seq": witness_seq}
            body["digest"] = _entry_digest(body)
            raw = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8") + b"\n"
            fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
            try:
                if os.write(fd, raw) != len(raw): raise OSError("short witness write")
                os.fsync(fd)
            finally: os.close(fd)
            return body

    def pin(self, log: CheckpointLog | None = None, *, at: str | None = None, allow_repin: bool = False) -> dict:
        """Publish a verified, strictly GROWN head; existing store must not be stale."""
        if log is None: log = CheckpointLog(self.journal_path)
        rows = log.rows()
        if not rows or not log.verify(): raise WitnessStoreError("journal missing/empty/invalid; refusing to pin")
        head = rows[-1]; prev = self.latest()
        return self.publish(head.root, head.seq, at=at, expected_prev_digest=prev["digest"] if prev else GENESIS, allow_repin=allow_repin)


def verify_against_witness(journal: CheckpointLog | str | Path, store: WitnessStore) -> dict:
    """Return ok True ONLY verified journal and chain and exact latest root+seq."""
    if not isinstance(store, WitnessStore): raise WitnessStoreError("WitnessStore required")
    try:
        store._guard()
        if not store.path.exists():
            return {"ok": False, "code": "no-witness", "expected_seq": None, "actual_seq": None}
        try:
            witness = store.rows()
        except WitnessStoreError:
            return {"ok": False, "code": "invalid-or-unreadable-input", "expected_seq": None, "actual_seq": None}
        if not witness: return {"ok": False, "code": "no-witness", "expected_seq": None, "actual_seq": None}
        obj = journal if isinstance(journal, CheckpointLog) else CheckpointLog(journal)
        jp = obj.path if isinstance(obj.path, Path) else Path(obj.path)
        if not jp.exists():
            return {"ok": False, "code": "invalid-or-empty-journal", "expected_seq": witness[-1]["seq"], "actual_seq": 0}
        head = obj.head()
        if head is None: return {"ok": False, "code": "invalid-or-empty-journal", "expected_seq": witness[-1]["seq"], "actual_seq": 0}
        last = witness[-1]
        if head.seq == last["seq"] and head.root == last["root"]:
            # Pin the verified store identity; caller must not substitute runtime journal path.
            return {"ok": True, "code": "ok", "expected_seq": last["seq"], "expected_root": last["root"], "actual_seq": head.seq, "actual_root": head.root, "witness_digest": last["digest"]}
        if head.seq < last["seq"]: code = "truncated-or-rollback"
        elif head.seq > last["seq"]: code = "journal-ahead-of-witness"
        else: code = "root-mismatch"
        return {"ok": False, "code": code, "expected_seq": last["seq"], "expected_root": last["root"], "actual_seq": head.seq, "actual_root": head.root}
    except (CheckpointError, OSError, ValueError):
        return {"ok": False, "code": "invalid-or-unreadable-input", "expected_seq": None, "actual_seq": None}
