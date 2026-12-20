"""T-522 pure owner-session state machine and local append-only audit.

No browser transport, network, OS permission or default runtime activation here.
The caller supplies a trusted monotonic-safe epoch clock. Each operation requires
its own exact capability lease, a non-reused op_id and, for state-changing actions,
an owner approval bound to the current lease/agent/task/operation/URL. A lease
proves policy eligibility, not identity authentication. Replay/crash claims are
limited to the documented local append path, not a synchronized DB transaction.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Mapping

from .adapter import CAPABILITIES, OPERATION_CAPABILITY, OPERATIONS, STATE_CHANGING
from .adapter import AdapterRefusal, FakeBrowserTransport, Profile

SCHEMA = "herness.browser-session.v1"
AUDIT_SCHEMA = "herness.browser-session.audit.v1"
STATES = ("idle", "observing", "navigating", "awaiting_owner", "interacting", "revoked", "exhausted")
OPS = {
    "observe": frozenset({"read_page", "read_text", "wait_loaded", "screenshot"}),
    "navigate": frozenset({"goto", "follow_link", "back"}),
    "interact": frozenset({"fill", "click", "submit_form", "change_setting"}),
}
FORBIDDEN = frozenset({"eval", "webmcp", "execute_js", "run_script", "capture_network", "upload",
                       "read_cookies", "read_storage", "set_cookies", "download", "clipboard_read", "devtools"})


class SessionRefusal(ValueError):
    def __init__(self, code: str, state: str = ""):
        super().__init__(code); self.code = code; self.state = state


@dataclass(frozen=True)
class Action:
    op_id: str
    agent: str
    task_id: str
    operation: str
    url: str = ""
    payload: Mapping | None = None
    approval_id: str | None = None


@dataclass(frozen=True)
class Lease:
    lease_id: str
    agent: str
    task_id: str
    capability: str
    expires_at: float
    origins: tuple[str, ...] = ()
    max_ops: int = 1
    revoked: bool = False


@dataclass(frozen=True)
class Approval:
    approval_id: str
    agent: str
    task_id: str
    lease_id: str
    operation: str
    url: str


def _canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def action_digest(action: Action) -> str:
    """Typed action bytes; never file paths or unverified free-form result text."""
    payload = _canonical({"op_id": action.op_id, "agent": action.agent, "task_id": action.task_id,
                          "operation": action.operation, "url": action.url, "payload": action.payload})
    return hashlib.sha256((SCHEMA + "\n" + payload).encode("utf-8")).hexdigest()


def _clock(now: float) -> float:
    if type(now) is bool or not isinstance(now, (int, float)) or now != now or now in (float("inf"), float("-inf")):
        raise SessionRefusal("bad-clock")
    return float(now)


def _host(url: str) -> str | None:
    from urllib.parse import urlsplit
    try:
        p = urlsplit(url)
        if p.scheme not in ("http", "https") or not p.hostname or p.username is not None or p.password is not None or p.fragment or p.port is None and ":" in p.netloc:
            return None
        return p.hostname.lower().rstrip(".")
    except ValueError:
        return None


def authorize(lease: Lease, action: Action, *, now: float, approval: Approval | None = None,
              used_op_ids: set[str] | None = None, ops_used: int = 0) -> str | None:
    """Return refusal code or None; pure and does not execute anything."""
    t = _clock(now)
    if type(lease) is not Lease or type(action) is not Action:
        return "typed-lease-and-action-required"
    for x in (lease.lease_id, lease.agent, lease.task_id, lease.capability, action.op_id, action.agent, action.task_id, action.operation):
        if not isinstance(x, str) or not x.strip() or len(x) > 256 or any(c in x for c in "\r\n\x00"):
            return "malformed-action-or-lease"
    if action.operation in FORBIDDEN or action.operation not in OPERATIONS:
        return "forbidden-operation"
    if lease.revoked:
        return "lease-revoked"
    if lease.capability not in CAPABILITIES or OPERATION_CAPABILITY[action.operation] != lease.capability:
        return "capability-mismatch"
    if (lease.agent, lease.task_id) != (action.agent, action.task_id):
        return "identity-or-task-mismatch"
    if type(lease.expires_at) is bool or not isinstance(lease.expires_at, (int, float)) or t >= lease.expires_at:
        return "lease-expired"
    if type(lease.max_ops) is not int or isinstance(lease.max_ops, bool) or lease.max_ops < 1:
        return "bad-budget"
    if type(ops_used) is not int or isinstance(ops_used, bool) or ops_used < 0 or ops_used >= lease.max_ops:
        return "exhausted"
    if used_op_ids is not None and action.op_id in used_op_ids:
        return "replayed-op"
    if lease.capability == "browser.interact":
        if action.operation not in STATE_CHANGING:
            return "forbidden-operation"
    if action.operation in ("goto", "follow_link", "back", "click", "fill", "submit_form", "change_setting"):
        if _host(action.url) is None:
            return "bad-url"
    if action.url:
        host = _host(action.url)
        if host is None:
            return "bad-url"
        if not lease.origins or not any(host == (o or "").lower().rstrip(".") for o in lease.origins):
            return "origin-not-allowed"
    if lease.capability == "browser.interact":
        if type(approval) is not Approval or (approval.approval_id, approval.agent, approval.task_id, approval.lease_id, approval.operation, approval.url) != (action.approval_id, lease.agent, lease.task_id, lease.lease_id, action.operation, action.url):
            return "owner-approval-required"
        if not str(approval.approval_id or "").strip():
            return "owner-approval-required"
    return None


class Session:
    """Single in-process turn plan/session with optional locked JSONL audit.

    A pending operation is held before invocation. Without an injected effect
    executor it becomes awaiting_owner (adapter seam), never auto-approved.
    A valid injected executor must be supplied by caller; it is test seam.
    """
    def __init__(self, *, audit_path: str | Path | None = None, clock=None, executor=None):
        self.state = "idle"
        self.lease: Lease | None = None
        self.clock = clock
        self.executor = executor
        self.audit_path = Path(audit_path) if audit_path is not None else None
        self.ops_used = 0
        self._seen: set[str] = set()
        self._pending: tuple[Lease, Action, str] | None = None
        self._approval: Approval | None = None
        self._last: dict = {}

    def _now(self) -> float:
        return _clock(self.clock() if callable(self.clock) else self.clock)

    def attach(self, lease: Lease) -> None:
        if self.state not in ("idle", "observing", "navigating", "exhausted") or self.lease is not None:
            raise SessionRefusal("active-or-terminal-session", self.state)
        if type(lease) is not Lease or not lease.origins or lease.max_ops < 1:
            raise SessionRefusal("invalid-lease", self.state)
        if lease.capability not in CAPABILITIES or lease.revoked or self._now() >= lease.expires_at:
            raise SessionRefusal("inactive-lease", self.state)
        self.lease = lease; self.state = "idle"

    def approve(self, approval: Approval) -> None:
        if type(approval) is not Approval or not approval.approval_id or approval.operation not in STATE_CHANGING or self.state not in ("awaiting_owner", "idle"):
            raise SessionRefusal("approval-not-applicable", self.state)
        if self.lease is None or self.lease.capability != "browser.interact":
            raise SessionRefusal("approval-not-applicable", self.state)
        self._approval = approval
        if self.state == "awaiting_owner":
            self.state = "idle"

    def revoke(self) -> None:
        if self.lease is not None:
            self.lease = replace(self.lease, revoked=True)
        self.state = "revoked"

    def _write(self, entry: dict) -> None:
        if self.audit_path is None:
            return
        raw = (_canonical(entry) + "\n").encode("utf-8")
        lock = self.audit_path.with_suffix(self.audit_path.suffix + ".lock")
        lock.parent.mkdir(parents=True, exist_ok=True)
        # msvcrt/posix lock held only by this method; same local protocol as task board.
        with open(lock, "a+b") as lf:
            if os.name == "nt":
                import msvcrt
                if lf.tell() == 0: lf.write(b"\0"); lf.flush()
                lf.seek(0); msvcrt.locking(lf.fileno(), msvcrt.LK_LOCK, 1)
            else:
                import fcntl
                fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
            try:
                if self.audit_path.exists() and self.audit_path.stat().st_size:
                    with self.audit_path.open("rb") as fp:
                        fp.seek(-1, 2)
                        if fp.read(1) != b"\n": raise SessionRefusal("torn-audit", self.state)
                fd = os.open(self.audit_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
                try:
                    if os.write(fd, raw) != len(raw): raise OSError("short audit write")
                    os.fsync(fd)
                finally:
                    os.close(fd)
            finally:
                if os.name == "nt":
                    import msvcrt
                    lf.seek(0); msvcrt.locking(lf.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(lf.fileno(), fcntl.LOCK_UN)

    def _event(self, event: str, action: Action | None = None, *, digest: str = "", now: float | None = None, detail: str = "") -> None:
        if now is None: now = self._now()
        stamp = datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self._write({"schema": AUDIT_SCHEMA, "session": SCHEMA, "seq": len(self._seen) + (1 if event == "decision" else 0),
                     "event": event, "agent": action.agent if action else (self.lease.agent if self.lease else ""),
                     "task_id": action.task_id if action else (self.lease.task_id if self.lease else ""),
                     "op_id": action.op_id if action else "", "action": action.operation if action else "",
                     "digest": digest, "decision": event, "status": self.state, "at": round(now, 3),
                     "time": stamp, "detail": detail})

    @property
    def pending(self) -> bool:
        return self._pending is not None

    def run(self, action: Action) -> dict:
        if self.state in ("revoked", "exhausted", "awaiting_owner"):
            raise SessionRefusal("state-not-ready:" + self.state, self.state)
        if self.lease is None:
            raise SessionRefusal("no-lease", self.state)
        now = self._now()
        if self.state == "interacting":
            raise SessionRefusal("one-effect-at-a-time", self.state)
        if self.lease.capability == "browser.interact":
            approval = self._approval
        else:
            approval = None
        code = authorize(self.lease, action, now=now, approval=approval, used_op_ids=self._seen, ops_used=self.ops_used)
        # bind pending action must not be swapped/forged; deny before execution.
        digest = action_digest(action)
        if code:
            self._event("refused", action, digest=digest, now=now, detail=code)
            if code in ("exhausted", "lease-expired", "lease-revoked"):
                self.state = "exhausted" if code == "exhausted" else ("revoked" if code == "lease-revoked" else self.state)
            raise SessionRefusal(code, self.state)
        try:
            self._event("decision", action, digest=digest, now=now, detail="allowed")
        except Exception:
            raise SessionRefusal("audit-unavailable", self.state)
        # Claim op_id before executor invocation; a crashed/duplicated op cannot re-run.
        self._seen.add(action.op_id)
        self._last = {"op_id": action.op_id, "digest": digest}
        if self.executor is None:
            self._pending = (self.lease, action, digest)
            self.state = "awaiting_owner"
            self._event("pending", action, digest=digest, now=now)
            return {"status": "awaiting_owner", "executed": False, "op_id": action.op_id, "action_digest": digest}
        self.state = {"browser.observe": "observing", "browser.navigate": "navigating", "browser.interact": "interacting"}[self.lease.capability]
        try:
            result = self.executor(action, self.lease)
        except Exception:
            self.state = "exhausted"
            self._event("execution-failed", action, digest=digest, now=now)
            raise
        self.ops_used += 1
        if self._approval is not None and action.approval_id == self._approval.approval_id:
            self._approval = None  # one approval at most one op
        self.state = "observing" if self.lease.capability == "browser.observe" else "navigating"
        if self.ops_used >= self.lease.max_ops:
            self.state = "exhausted"
        self._event("completed", action, digest=digest, now=self._now())
        return {"status": "completed", "executed": True, "op_id": action.op_id, "action_digest": digest, "ops_used": self.ops_used}

    def resume_pending(self, action: Action) -> dict:
        """After error, only exact same pending digest is accepted; no blind replay."""
        if self.state != "awaiting_owner" or self._pending is None or self.executor is None:
            raise SessionRefusal("no-resumable-effect", self.state)
        lease, saved, digest = self._pending
        if action != saved or action_digest(action) != digest or lease is not self.lease:
            raise SessionRefusal("pending-mismatch", self.state)
        return self._commit_effect(lease, action, digest)

    def _commit_effect(self, lease: Lease, action: Action, digest: str) -> dict:
        now = self._now()
        if lease.revoked or self.state == "revoked": raise SessionRefusal("lease-revoked", self.state)
        if now >= lease.expires_at: self._pending = None; self.state = "exhausted"; raise SessionRefusal("lease-expired", self.state)
        self.state = {"browser.observe": "observing", "browser.navigate": "navigating", "browser.interact": "interacting"}[lease.capability]
        self._pending = None
        try:
            result = self.executor(action, lease)
        except Exception:
            self.state = "exhausted"; self._event("execution-failed", action, digest=digest); raise
        self.ops_used += 1
        if self._approval is not None and action.approval_id == self._approval.approval_id: self._approval = None
        self.state = "exhausted" if self.ops_used >= lease.max_ops else ("observing" if lease.capability == "browser.observe" else "navigating")
        self._event("completed", action, digest=digest, now=self._now())
        return {"status": "completed", "executed": True, "op_id": action.op_id, "action_digest": digest, "ops_used": self.ops_used}
