"""T-483 / ORCA adoption P2: explicit per-agent/per-cell consent store (pure, append-only JSONL, no network).

From Orca capability+consent model (T-469): a capability must be granted explicitly by the owner
before use; consent is per (agent, cell, capability), has version/expiry/reason/granted_by and can be
revoked (generation++). An ask() creates a pending request; grant() requires an explicit owner id
string (not a bool/empty/"system"/"auto"). check() requires valid unexpired consent AND a valid
T-461-like lease (LeaseTable.check-like duck: lease object with status? we take a lease_id and
optional lease_check callback or a T-461 LeaseTable; without lease integration consent alone is NOT enough).
Append-only JSONL: each ask/grant/revoke appends an event line; state rebuilt by replay; file is never rewritten.

ConsentStore(path, *, clock=time.time)
  ask(agent, cell, capability, reason="") -> dict record (status pending) + appended event
  grant(agent, cell, capability, granted_by, ttl_s=3600, reason="") -> ConsentRecord (requires pending ask? auto-asks if none; explicit owner only)
  revoke(agent, cell, capability, by) -> generation++
  pending() -> list outstanding asks not decided
  check(agent, cell, capability, *, lease=None, now=None) -> dict {allowed, code, generation, expires_at}
  record(agent, cell, capability) -> ConsentRecord|None; records() -> all
Typed refusals raise ConsentError(code in bad-input/owner-required/not-pending/already-granted/not-found/expired/revoked/...)
"""
from __future__ import annotations

import json
import os
import threading
import time
import uuid
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Callable

SCHEMA = "herness.lease-consent.v1"
FORBIDDEN_OWNERS = frozenset({"", "system", "auto", "none", "null", "anonymous", "root", "bot", "agent", "self"})


class ConsentError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code; self.message = message

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message}


@dataclass
class ConsentRecord:
    agent: str
    cell: str
    capability: str
    status: str = "pending"      # pending | granted | revoked | expired
    granted_at: float = 0.0
    expires_at: float = 0.0
    granted_by: str = ""
    reason: str = ""
    generation: int = 0
    asked_at: float = 0.0
    revoked_at: float = 0.0
    revoked_by: str = ""

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)

    def is_active(self, now: float) -> bool:
        return self.status == "granted" and now < self.expires_at and self.generation >= 1


def _key(agent: str, cell: str, capability: str) -> tuple[str, str, str]:
    return (str(agent), str(cell), str(capability))


class ConsentStore:
    def __init__(self, path: str | os.PathLike[str] | None = None, *, clock: Callable[[], float] | None = None):
        self._clock = clock or time.time
        self._lock = threading.RLock()
        self._records: dict[tuple[str, str, str], ConsentRecord] = {}
        self._log: list[dict[str, Any]] = []
        self.path = Path(path) if path is not None else None
        if self.path is not None and self.path.exists():
            self._replay()

    def now(self) -> float:
        return float(self._clock())

    def _append(self, event: dict[str, Any]) -> None:
        self._log.append(event)
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")

    def _replay(self) -> None:
        assert self.path is not None
        for lineno, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ConsentError("corrupt-log", f"{self.path}:{lineno}: {exc}") from exc
            if ev.get("schema") != SCHEMA:
                raise ConsentError("corrupt-log", f"{self.path}:{lineno}: wrong schema")
            op = ev.get("op"); key = _key(ev.get("agent", ""), ev.get("cell", ""), ev.get("capability", ""))
            self._log.append(ev)
            if op == "ask":
                self._records.setdefault(key, ConsentRecord(agent=key[0], cell=key[1], capability=key[2], status="pending", reason=str(ev.get("reason", "")), asked_at=float(ev.get("at", 0.0))))
            elif op == "grant":
                rec = self._records.get(key) or ConsentRecord(agent=key[0], cell=key[1], capability=key[2])
                rec.status = "granted"; rec.granted_at = float(ev.get("at", 0.0)); rec.expires_at = float(ev.get("expires_at", 0.0))
                rec.granted_by = str(ev.get("granted_by", "")); rec.reason = str(ev.get("reason", rec.reason)); rec.asked_at = float(ev.get("at", 0.0)) if rec.asked_at == 0 else rec.asked_at
                rec.granted_at = float(ev.get("at", 0.0)); rec.expires_at = float(ev.get("expires_at", 0.0)); rec.reason = str(ev.get("reason", rec.reason)); rec.granted_by = str(ev.get("granted_by", "")); rec.asked_at = float(ev.get("asked_at", rec.asked_at or ev.get("at", 0.0)))
                rec.generation += 1
                rec.status = "granted"; rec.granted_at = float(ev.get("at", 0.0)); rec.expires_at = float(ev.get("expires_at", 0.0)); rec.granted_by = str(ev.get("granted_by", "")); rec.reason = str(ev.get("reason", rec.reason)); rec.asked_at = float(ev.get("asked_at", rec.asked_at or ev.get("at", 0.0)))
                rec.revoked_at = 0.0; rec.revoked_by = ""
                self._records[key] = rec
            elif op == "revoke":
                rec = self._records.get(key)
                if rec is None:
                    rec = ConsentRecord(agent=key[0], cell=key[1], capability=key[2])
                rec.generation += 1; rec.status = "revoked"; rec.revoked_at = float(ev.get("at", 0.0)); rec.revoked_by = str(ev.get("by", ""))
                self._records[key] = rec

    def ask(self, agent: str, cell: str, capability: str, reason: str = "") -> dict[str, Any]:
        if not agent or not cell or not capability:
            raise ConsentError("bad-input", "agent, cell and capability are required")
        with self._lock:
            key = _key(agent, cell, capability)
            existing = self._records.get(key)
            if existing is not None and existing.status == "granted" and self.now() < existing.expires_at:
                return {"status": "already-granted", "record": existing.as_dict()}
            if existing is not None and existing.status == "pending":
                return {"status": "pending", "record": existing.as_dict()}
            now = self.now()
            rec = ConsentRecord(agent=agent, cell=cell, capability=capability, status="pending", reason=str(reason), asked_at=now, generation=existing.generation if existing else 0)
            self._records[key] = rec
            self._append({"schema": SCHEMA, "op": "ask", "agent": agent, "cell": cell, "capability": capability, "reason": str(reason), "at": now, "generation": rec.generation})
            return {"status": "pending", "record": rec.as_dict()}

    def grant(self, agent: str, cell: str, capability: str, granted_by: str, *, ttl_s: float = 3600.0, reason: str = "") -> ConsentRecord:
        if not isinstance(granted_by, str) or granted_by.strip().lower() in FORBIDDEN_OWNERS or len(granted_by.strip()) < 2:
            raise ConsentError("owner-required", "grant requires an explicit owner id string (not system/auto/agent/empty)")
        if isinstance(ttl_s, bool) or not isinstance(ttl_s, (int, float)) or ttl_s <= 0:
            raise ConsentError("bad-input", "ttl_s must be > 0")
        with self._lock:
            key = _key(agent, cell, capability)
            existing = self._records.get(key)
            now = self.now()
            if existing is not None and existing.status == "granted" and now < existing.expires_at:
                raise ConsentError("already-granted", "consent already active; revoke first or wait expiry")
            rec = existing or ConsentRecord(agent=agent, cell=cell, capability=capability)
            asked_at = rec.asked_at or now
            rec.generation += 1; rec.status = "granted"; rec.granted_at = now; rec.expires_at = now + float(ttl_s)
            rec.granted_by = granted_by.strip(); rec.reason = str(reason) or rec.reason; rec.asked_at = asked_at; rec.revoked_at = 0.0; rec.revoked_by = ""
            self._records[key] = rec
            self._append({"schema": SCHEMA, "op": "grant", "agent": agent, "cell": cell, "capability": capability, "granted_by": rec.granted_by, "reason": rec.reason, "at": now, "expires_at": rec.expires_at, "asked_at": asked_at, "generation": rec.generation})
            return rec

    def revoke(self, agent: str, cell: str, capability: str, by: str = "owner") -> ConsentRecord:
        with self._lock:
            key = _key(agent, cell, capability)
            rec = self._records.get(key)
            if rec is None:
                raise ConsentError("not-found", "no consent record for this (agent, cell, capability)")
            rec.generation += 1; rec.status = "revoked"; rec.revoked_at = self.now(); rec.revoked_by = str(by)
            self._records[key] = rec
            self._append({"schema": SCHEMA, "op": "revoke", "agent": agent, "cell": cell, "capability": capability, "by": str(by), "at": rec.revoked_at, "generation": rec.generation})
            return rec

    def record(self, agent: str, cell: str, capability: str) -> ConsentRecord | None:
        with self._lock:
            return self._records.get(_key(agent, cell, capability))

    def records(self) -> list[ConsentRecord]:
        with self._lock:
            return list(self._records.values())

    def pending(self) -> list[dict[str, Any]]:
        with self._lock:
            return [r.as_dict() for r in self._records.values() if r.status == "pending"]

    def check(self, agent: str, cell: str, capability: str, *, lease: Any = None, now: float | None = None,
              lease_check: Callable[[], Any] | None = None) -> dict[str, Any]:
        """Valid unexpired consent AND a valid lease.

        `lease` accepts: None (no lease supplied -> lease-required), a T-461-like LeaseTable object
        with check(lease_id,...)? or a dict {"lease_id":..., "allowed":...}. Simplest: pass
        `lease_check=callable` returning dict {"allowed":bool,"code":str} (e.g. wrapping LeaseTable.check),
        or `lease` = object with `.allowed` bool or dict with "allowed". Without evidence of a valid
        lease the answer is False (fail-closed) — consent alone is NOT sufficient.
        """
        t = self.now() if now is None else float(now)
        with self._lock:
            rec = self._records.get(_key(agent, cell, capability))
        if rec is None:
            return {"allowed": False, "code": "no-consent", "generation": 0, "expires_at": None}
        if rec.status == "pending":
            return {"allowed": False, "code": "consent-pending", "generation": rec.generation, "expires_at": None}
        if rec.status == "revoked":
            return {"allowed": False, "code": "consent-revoked", "generation": rec.generation, "expires_at": rec.expires_at}
        if t >= rec.expires_at:
            return {"allowed": False, "code": "consent-expired", "generation": rec.generation, "expires_at": rec.expires_at}
        if rec.status != "granted":
            return {"allowed": False, "code": "no-consent", "generation": rec.generation, "expires_at": rec.expires_at}
        lease_ok = False; lease_code = "lease-required"
        if lease_check is not None:
            try:
                lr = lease_check()
                lease_ok = bool(lr.get("allowed")); lease_code = str(lr.get("code", "lease-denied" if not lease_ok else "ok"))
            except Exception as exc:  # noqa: BLE001
                lease_ok = False; lease_code = f"lease-error:{type(exc).__name__}"
        elif isinstance(lease, dict):
            lease_ok = bool(lease.get("allowed")); lease_code = str(lease.get("code", "ok" if lease_ok else "lease-denied"))
        elif lease is not None:
            lease_ok = bool(getattr(lease, "allowed", False)); lease_code = str(getattr(lease, "code", "ok" if lease_ok else "lease-denied"))
        if not lease_ok:
            return {"allowed": False, "code": lease_code, "generation": rec.generation, "expires_at": rec.expires_at}
        return {"allowed": True, "code": "ok", "generation": rec.generation, "expires_at": rec.expires_at}
