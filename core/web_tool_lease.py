"""T-461 / web_search Q17/Q19: capability lease contract helper (pure, in-memory, no network).

CapabilityLease grants (agent, cell, capability) for a scope+ttl, optionally single-use;
LeaseTable issues/revokes/checks/consumes atomically under a thread lock with injectable
clock.  Independent of triad/tool_cells.py but same vocabulary (cell names, capabilities,
agent names) so a ToolRouter (core/tools.py) could consult it before dispatch.
No integration/wiring here: contract + tests only.
"""
from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field, replace
from typing import Any, Callable

SCHEMA = "herness.web-tool-lease.v1"
LEASE_STATUSES = ("active", "revoked", "expired", "consumed")


class LeaseRefusal(Exception):
    """Typed refusal for lease operations."""

    def __init__(self, code: str, message: str, *, lease_id: str = ""):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.lease_id = lease_id

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message, "lease_id": self.lease_id}


@dataclass
class CapabilityLease:
    lease_id: str
    agent: str
    cell: str
    capability: str
    scope: str                 # e.g. "cell:web/search" or "agent:executor-research@cell:web" — must match capability+cell
    ttl_s: float
    issued_at: float
    issuer: str
    single_use: bool = False
    generation: int = 1
    revoked_at: float | None = None
    consumed_at: float | None = None
    uses: int = 0

    def status(self, now: float) -> str:
        if self.revoked_at is not None:
            return "revoked"
        if self.consumed_at is not None or (self.single_use and self.uses > 0):
            return "consumed"
        if now >= self.issued_at + self.ttl_s:
            return "expired"
        return "active"

    def as_dict(self, now: float | None = None) -> dict[str, Any]:
        out = {"schema": SCHEMA, "lease_id": self.lease_id, "agent": self.agent, "cell": self.cell,
               "capability": self.capability, "scope": self.scope, "ttl_s": self.ttl_s,
               "issued_at": self.issued_at, "issuer": self.issuer, "single_use": self.single_use,
               "generation": self.generation, "revoked_at": self.revoked_at,
               "consumed_at": self.consumed_at, "uses": self.uses}
        if now is not None:
            out["status"] = self.status(now)
        return out


def scope_matches(scope: str, *, agent: str, cell: str, capability: str) -> bool:
    """Scope formats accepted (exact, no wildcards):
       'cell:<cell>/<capability>'                — any agent with that cell+capability
       'agent:<agent>@cell:<cell>/<capability>'  — only that agent
       'agent:<agent>@<capability>'              — agent + capability, any cell? -> NOT accepted (cell required)
    """
    if not isinstance(scope, str) or not scope:
        return False
    if scope == f"cell:{cell}/{capability}":
        return True
    if scope == f"agent:{agent}@cell:{cell}/{capability}":
        return True
    return False




@dataclass(frozen=True)
class LeaseGrant:
    """T-490 immutable lease grant (DSH: full-action binding, audience, nonce, revocation)."""
    lease_id: str
    agent: str
    cell: str
    capability: str
    scope: str
    ttl_s: float
    issued_at: float
    issuer: str
    audience: str
    nonce: str
    action_digest: str
    budget: int
    revocation_epoch: int = 1
    single_use: bool = True

    def status(self, now: float, *, revocation_epoch: int = 1) -> str:
        if revocation_epoch > self.revocation_epoch:
            return "revoked"
        if self.single_use and self.budget <= 0:
            return "consumed"
        if now >= self.issued_at + self.ttl_s:
            return "expired"
        return "active"


def _action_digest(agent: str, cell: str, capability: str, scope: str, action: str) -> str:
    import hashlib
    return hashlib.sha256(f"{agent}|{cell}|{capability}|{scope}|{action}".encode("utf-8")).hexdigest()


class LeaseGrantTable:
    """T-490 immutable grant table with atomic check+consume bound to whole action, audience, nonce, revocation epoch and budget. Pure in-memory; NOT wired into runtime/ToolRouter."""

    def __init__(self, *, clock: Callable[[], float] | None = None):
        self._clock = clock or time.monotonic
        self._lock = threading.Lock()
        self._grants: dict[str, LeaseGrant] = {}
        self._spent_nonces: set[tuple[str, str]] = set()
        self._revocation_epoch = 1
        self.receipts: list[dict[str, Any]] = []

    def now(self) -> float:
        return float(self._clock())

    def issue(self, *, agent: str, cell: str, capability: str, scope: str, ttl_s: float,
              issuer: str, audience: str, nonce: str, action: str, budget: int = 1,
              single_use: bool = True) -> LeaseGrant:
        if not agent or not cell or not capability or not issuer or not audience or not nonce:
            raise LeaseRefusal("bad-input", "agent, cell, capability, issuer, audience, nonce required")
        if ttl_s <= 0 or budget <= 0:
            raise LeaseRefusal("bad-input", "ttl_s and budget must be > 0")
        if not scope_matches(scope, agent=agent, cell=cell, capability=capability):
            raise LeaseRefusal("scope-mismatch", "scope does not match request identity")
        if self._revocation_epoch > 1:
            self._revocation_epoch += 1
        digest = _action_digest(agent, cell, capability, scope, action)
        with self._lock:
            g = LeaseGrant(lease_id="G-" + uuid.uuid4().hex[:12], agent=agent, cell=cell, capability=capability,
                           scope=scope, ttl_s=float(ttl_s), issued_at=self.now(), issuer=issuer,
                           audience=audience, nonce=nonce, action_digest=digest, budget=int(budget),
                           revocation_epoch=self._revocation_epoch, single_use=single_use)
            self._grants[g.lease_id] = g
            return g

    def revoke_all(self) -> int:
        with self._lock:
            self._revocation_epoch += 1
            return self._revocation_epoch

    def consume_bound(self, grant: LeaseGrant, *, agent: str, cell: str, capability: str, scope: str,
                      audience: str, action: str, nonce: str, now: float | None = None) -> dict[str, Any]:
        with self._lock:
            g = self._grants.get(grant.lease_id) or grant
            current_now = self.now() if now is None else now
            st = g.status(current_now, revocation_epoch=self._revocation_epoch)
            codes = {"revoked": "lease-revoked", "expired": "lease-expired", "consumed": "lease-consumed"}
            if st != "active":
                raise LeaseRefusal(codes.get(st, "lease-" + st), "grant not active", lease_id=g.lease_id)
            if (g.agent, g.cell, g.capability, g.scope) != (agent, cell, capability, scope):
                raise LeaseRefusal("capability-mismatch", "grant identity/scope mismatch", lease_id=g.lease_id)
            if g.audience != audience:
                raise LeaseRefusal("audience-mismatch", "audience mismatch", lease_id=g.lease_id)
            if g.nonce != nonce:
                raise LeaseRefusal("nonce-mismatch", "nonce mismatch", lease_id=g.lease_id)
            if (g.lease_id, nonce) in self._spent_nonces:
                raise LeaseRefusal("lease-consumed", "replay refused (nonce spent)", lease_id=g.lease_id)
            if _action_digest(agent, cell, capability, scope, action) != g.action_digest:
                raise LeaseRefusal("action-mismatch", "full-action digest mismatch", lease_id=g.lease_id)
            self._spent_nonces.add((g.lease_id, nonce))
            remaining = g.budget - 1
            self._grants[g.lease_id] = replace(g, budget=remaining, single_use=g.single_use and remaining <= 0)
            receipt = {"lease_id": g.lease_id, "grant_id": g.lease_id, "agent": agent, "cell": cell,
                       "capability": capability, "scope": scope, "audience": audience, "action_digest": g.action_digest,
                       "nonce": nonce, "remaining": remaining, "at": current_now}
            self.receipts.append(receipt)
            return receipt


class LeaseTable:
    def __init__(self, *, clock: Callable[[], float] | None = None):
        self._clock = clock or time.monotonic
        self._lock = threading.Lock()
        self._leases: dict[str, CapabilityLease] = {}

    def now(self) -> float:
        return float(self._clock())

    def issue(self, *, agent: str, cell: str, capability: str, scope: str, ttl_s: float,
              issuer: str, single_use: bool = False) -> CapabilityLease:
        if not agent or not cell or not capability or not issuer:
            raise LeaseRefusal("bad-input", "agent, cell, capability and issuer are required")
        if ttl_s <= 0:
            raise LeaseRefusal("bad-input", "ttl_s must be > 0 (no implicit default TTL)")
        if not scope_matches(scope, agent=agent, cell=cell, capability=capability):
            raise LeaseRefusal("scope-mismatch", f"scope {scope!r} does not name cell:{cell}/{capability} (agent {agent})")
        with self._lock:
            lease = CapabilityLease(lease_id="L-" + uuid.uuid4().hex[:12], agent=agent, cell=cell,
                                    capability=capability, scope=scope, ttl_s=float(ttl_s),
                                    issued_at=self.now(), issuer=issuer, single_use=bool(single_use))
            self._leases[lease.lease_id] = lease
            return lease

    def get(self, lease_id: str) -> CapabilityLease:
        with self._lock:
            lease = self._leases.get(lease_id)
        if lease is None:
            raise LeaseRefusal("unknown-lease", f"no such lease {lease_id!r}", lease_id=lease_id)
        return lease

    def revoke(self, lease_id: str) -> CapabilityLease:
        with self._lock:
            lease = self._leases.get(lease_id)
            if lease is None:
                raise LeaseRefusal("unknown-lease", f"no such lease {lease_id!r}", lease_id=lease_id)
            if lease.revoked_at is None:
                lease.revoked_at = self.now()
                lease.generation += 1
            return lease

    def check(self, lease_id: str, *, agent: str, cell: str, capability: str) -> dict[str, Any]:
        """Non-consuming check: returns {allowed, code?, status, lease_id}."""
        with self._lock:
            lease = self._leases.get(lease_id)
            if lease is None:
                return {"allowed": False, "code": "unknown-lease", "status": "missing", "lease_id": lease_id}
            st = lease.status(self.now())
            if st != "active":
                return {"allowed": False, "code": {"revoked": "lease-revoked", "expired": "lease-expired",
                                                   "consumed": "lease-consumed"}[st], "status": st, "lease_id": lease_id}
            if lease.agent != agent:
                return {"allowed": False, "code": "agent-mismatch", "status": st, "lease_id": lease_id}
            if lease.cell != cell or lease.capability != capability:
                return {"allowed": False, "code": "capability-mismatch", "status": st, "lease_id": lease_id}
            if not scope_matches(lease.scope, agent=agent, cell=cell, capability=capability):
                return {"allowed": False, "code": "scope-mismatch", "status": st, "lease_id": lease_id}
            return {"allowed": True, "status": st, "lease_id": lease_id}

    def consume(self, lease_id: str, *, agent: str, cell: str, capability: str) -> CapabilityLease:
        """Atomic check+consume (under lock); refuses typed. Consumes a use for single_use leases."""
        with self._lock:
            lease = self._leases.get(lease_id)
            if lease is None:
                raise LeaseRefusal("unknown-lease", f"no such lease {lease_id!r}", lease_id=lease_id)
            now = self.now()
            st = lease.status(now)
            if st == "revoked":
                raise LeaseRefusal("lease-revoked", "lease revoked", lease_id=lease_id)
            if st == "expired":
                raise LeaseRefusal("lease-expired", "lease expired", lease_id=lease_id)
            if st == "consumed":
                raise LeaseRefusal("lease-consumed", "single-use lease already consumed (replay refused)", lease_id=lease_id)
            if lease.agent != agent:
                raise LeaseRefusal("agent-mismatch", f"lease issued to {lease.agent!r}, not {agent!r}", lease_id=lease_id)
            if lease.cell != cell or lease.capability != capability:
                raise LeaseRefusal("capability-mismatch", f"lease is for {lease.cell}/{lease.capability}, not {cell}/{capability}", lease_id=lease_id)
            if not scope_matches(lease.scope, agent=agent, cell=cell, capability=capability):
                raise LeaseRefusal("scope-mismatch", "scope does not match request", lease_id=lease_id)
            lease.uses += 1
            if lease.single_use:
                lease.consumed_at = now
            return lease

    def snapshot(self) -> list[dict[str, Any]]:
        with self._lock:
            now = self.now()
            return [l.as_dict(now) for l in self._leases.values()]


def check_against_tool_map(tool_map: Any, *, cell: str, capability: str) -> bool:
    """Adapter semantics over triad.tool_cells.ToolMap (duck-typed: needs by_name(cell).capabilities)."""
    try:
        c = tool_map.by_name(cell)
    except Exception:  # noqa: BLE001
        return False
    return capability in getattr(c, "capabilities", ())
