"""T-526: explicit capability_check adapter over web-tool LeaseTable and ConsentStore.

Pure orchestration, no runtime wiring and no new permissions.  The bridge passes
only (agent, task, capability, url); the caller must supply trusted tables and,
when the lease is single-use, an explicit lease_id lookup already bound to that
agent/task (see make_capability_check). No transport or clock I/O here: ``now``
is either a supplied epoch value/callable, else the injected lease clock.
"""
from __future__ import annotations

import math

from .web_tool_lease import LeaseRefusal


def _path(capability: object) -> tuple[str, str] | None:
    # network.fetch in this bridge maps to scoped browser capability! Never
    # generalize to shell, file write or arbitrary URLs: scope below is exact.
    if capability != "network.fetch":
        return None
    return "browser", "network.fetch"


def _now(now, table):
    clock = now if callable(now) else (lambda: now) if now is not None else (table.now if hasattr(table, "now") else None)
    if clock is None:
        return None
    try:
        value = float(clock())
    except Exception:
        return None
    return value if math.isfinite(value) else None


def make_capability_check(lease_table, consent_store, *, now=None, agent="", task_id="", cell="browser", capability="network.fetch", lease_id=None, consume=True):
    """Return bridge check(agent_id, task_id, capability, url) -> None | refusal code.

    A lease explicitly issued to one ``agent@cell:...`` or exact cell scope matches
    in the table. When multiple leases exist, an explicitly selected ``lease_id``
    is required; no automatic 'pick the first' and no unrelated lease borrow.
    ``agent`` may be a mapping {(agent_id, task_id): lease_id}, or callback.
    For single-use leases a refused check (missing/expired consent) does not
    consume; accepted check consumes exactly once. The bridge's URLs are
    checked by its own exact-allowlist policy BEFORE this callback. Consent and
    lease checks are not authenticated identities: owner/issuer objects are
    caller-trusted in-process dependencies.
    """
    if not hasattr(lease_table, "consume") or not hasattr(lease_table, "check") or not hasattr(lease_table, "snapshot") or not hasattr(consent_store, "check"):
        raise TypeError("lease_table and consent_store APIs required")
    if not isinstance(cell, str) or not cell or capability != "network.fetch" or not isinstance(lease_id, (str, type(None), dict)):
        raise ValueError("only exact browser/network.fetch capability adapter is supported")

    def select(agent_name: str, task: str) -> str | None:
        if isinstance(agent, dict):
            return agent.get((agent_name, task)) or agent.get(agent_name)
        if callable(agent):
            return agent(agent_name, task)
        return lease_id

    def check(agent_id, task, requested_capability, url):
        path = _path(requested_capability)
        if path is None or not isinstance(agent_id, str) or not agent_id.strip() or not isinstance(task, str) or not task.strip():
            return "capability-mismatch"
        t = _now(now, lease_table)
        if t is None:
            return "clock-unavailable"
        lid = select(agent_id, task)
        if lid is None and lease_id is None:
            # Select only a table lease issued to this exact agent + exact scope.
            try:
                matches = [row["lease_id"] for row in lease_table.snapshot()
                           if row.get("agent") == agent_id and row.get("cell") == cell
                           and row.get("capability") == capability and row.get("scope") == f"agent:{agent_id}@cell:{cell}/{capability}"
                           and row.get("status") == "active"]
            except Exception:
                return "lease-check-error"
            lid = matches[0] if len(matches) == 1 else None
        if not isinstance(lid, str) or not lid.strip():
            return "lease-required"
        try:
            lc = lease_table.check(lid, agent=agent_id, cell=cell, capability=capability)
        except Exception:
            return "lease-check-error"
        if not isinstance(lc, dict) or lc.get("allowed") is not True:
            return str(lc.get("code", "lease-denied")) if isinstance(lc, dict) else "lease-check-error"
        try:
            # ConsentStore.check independently verifies consent AND takes our
            # already validated lease evidence; it does not consume a use.
            lease_evidence = {"allowed": True, "lease_id": lid, "status": lc.get("status", "active")}
            c = consent_store.check(agent_id, cell, capability, now=t, lease=lease_evidence)
        except Exception:
            return "consent-check-error"
        if not isinstance(c, dict) or c.get("allowed") is not True:
            return str(c.get("code", "consent-denied")) if isinstance(c, dict) else "consent-check-error"
        if not consume:
            return None
        try:
            lease_table.consume(lid, agent=agent_id, cell=cell, capability=capability)
        except LeaseRefusal as exc:
            return exc.code
        except Exception:
            return "lease-consume-error"
        return None

    check.lease_id_for = select
    return check
