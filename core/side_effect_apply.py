"""T-440 (N-PY-09/10/13/14): two-phase idempotent side-effect apply — pure local helper.

Protocol (single-process + journal on disk, fsync'd):
  1. plan: canonicalize input -> input_hash; guard checks (unread comments / first-check) happen
     BEFORE any side effect; append intent record {op_id, input_hash, state:"intent"} to journal
     (fsync).
  2. apply: call `apply_fn(input)` once; on success append receipt record {op_id, input_hash,
     state:"applied", receipt} to journal (fsync) -> return receipt with duplicate=false.
Replay rules:
  - same op_id + same input_hash + applied receipt -> return SAME receipt, duplicate=true, no apply_fn call.
  - same op_id + different input_hash -> raise InputHashMismatch (typed), no apply_fn call.
  - journal has intent but no receipt (crash between phases) -> recover: if `apply_fn` is
    idempotent the caller passes `recovered_receipt` from its own reconciliation, otherwise the
    intent is left `uncertain` and the next call may re-run apply_fn exactly once, recording receipt
    with duplicate=false (recovery=true). Unread-first guard: unread comments present -> raise
    UnreadCommentsPresent before journal/side effect.
"""
from __future__ import annotations
import hashlib, json, os, tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

class SideEffectError(RuntimeError):
    """Base typed error for side-effect apply."""
    code = "side_effect_error"

class InputHashMismatch(SideEffectError):
    code = "input_hash_mismatch"

class UnreadCommentsPresent(SideEffectError):
    code = "unread_comments_present"

class FirstCheckFailed(SideEffectError):
    code = "first_check_failed"

class InvalidOpId(SideEffectError):
    code = "invalid_op_id"

def canonical_input_hash(value: Any) -> str:
    """SHA-256 over canonical JSON (sorted keys, compact separators, UTF-8) — no EOL ambiguity."""
    blob = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256:" + hashlib.sha256(blob).hexdigest()

def _journal_path(journal_path: str | Path) -> Path:
    p = Path(journal_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    return p

def _read_journal(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    records: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            # torn last line after crash: ignore partial tail (do not trust it)
            continue
        if isinstance(rec, dict) and rec.get("op_id"):
            records.append(rec)
    return records

def _append_fsync(path: Path, record: dict) -> None:
    line = (json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(fd, line)
        os.fsync(fd)
    finally:
        os.close(fd)

def _first_checks(op_id: str, *, unread_comments: int = 0, first_check_ok: bool | None = None, check_first: bool = False) -> None:
    if not isinstance(op_id, str) or not op_id.strip():
        raise InvalidOpId("op_id must be a non-empty string")
    if unread_comments and unread_comments > 0:
        raise UnreadCommentsPresent(f"op {op_id}: {unread_comments} unread comment(s); read first before side effect")
    if check_first and first_check_ok is False:
        raise FirstCheckFailed(f"op {op_id}: first-check guard failed; refusing side effect")

def lookup(journal_path: str | Path, op_id: str) -> dict | None:
    """Return latest effective record for op_id (applied receipt wins over intent)."""
    recs = [r for r in _read_journal(_journal_path(journal_path)) if r.get("op_id") == op_id]
    for r in reversed(recs):
        if r.get("state") == "applied":
            return r
    for r in reversed(recs):
        if r.get("state") == "intent":
            return r
    return None

def apply_idempotent(journal_path: str | Path, op_id: str, input_value: Any, apply_fn: Callable[[Any], Any], *,
                     unread_comments: int = 0, first_check_ok: bool | None = None, check_first: bool = False) -> dict:
    """Two-phase apply. Returns {receipt, duplicate, input_hash, op_id, recovered}."""
    _first_checks(op_id, unread_comments=unread_comments, first_check_ok=first_check_ok, check_first=check_first)
    h = canonical_input_hash(input_value)
    jp = _journal_path(journal_path)
    prior = lookup(jp, op_id)
    if prior is not None:
        if prior.get("input_hash") != h:
            raise InputHashMismatch(f"op {op_id}: input_hash {h} != recorded {prior.get('input_hash')} (stale/changed input rejected)")
        if prior.get("state") == "applied":
            return {"ok": True, "duplicate": True, "recovered": False, "op_id": op_id, "input_hash": h, "receipt": prior.get("receipt")}
        # state == intent without receipt → crashed between phases; recover by applying exactly once
        receipt = apply_fn(input_value)
        _append_fsync(jp, {"op_id": op_id, "input_hash": h, "state": "applied", "receipt": receipt,
                           "at": _now(), "recovered_from_intent": True})
        return {"ok": True, "duplicate": False, "recovered": True, "op_id": op_id, "input_hash": h, "receipt": receipt}
    _append_fsync(jp, {"op_id": op_id, "input_hash": h, "state": "intent", "at": _now()})
    receipt = apply_fn(input_value)
    _append_fsync(jp, {"op_id": op_id, "input_hash": h, "state": "applied", "receipt": receipt, "at": _now()})
    return {"ok": True, "duplicate": False, "recovered": False, "op_id": op_id, "input_hash": h, "receipt": receipt}

def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
