"""T-526 deterministic checks: consent + T-461 lease consume for bridge network.fetch."""
from __future__ import annotations
import tempfile
import unittest
from pathlib import Path

from core.web_tool_lease import LeaseTable
from core.lease_consent import ConsentStore
from core.bridge_capability import make_capability_check
from core.network_bridge import NetworkBridge, BridgeRequest

URL = "https://docs.example/search?q=test"


def fixture(agent="agent-a", task="T-1", ttl=60, single=True):
    d = tempfile.TemporaryDirectory(); path = Path(d.name) / "consent.jsonl"
    now = [100.0]
    table = LeaseTable(clock=lambda: now[0]); store = ConsentStore(path, clock=lambda: now[0])
    store.grant(agent, "browser", "network.fetch", "owner-alice", ttl_s=ttl)
    lease = table.issue(agent=agent, cell="browser", capability="network.fetch", scope=f"agent:{agent}@cell:browser/network.fetch", ttl_s=ttl, issuer="owner", single_use=single)
    return d, now, table, store, lease


class BridgeCapabilityTests(unittest.TestCase):
    def test_missing_expired_revoked_denied_without_consume(self):
        d, now, table, store, lease = fixture(); self.addCleanup(d.cleanup)
        ck = make_capability_check(table, store, now=lambda: now[0], lease_id=lease.lease_id)
        self.assertIsNone(ck("agent-a", "T-1", "network.fetch", URL))
        self.assertEqual(ck("agent-a", "T-1", "network.fetch", URL), "lease-consumed")
        self.assertEqual(table.get(lease.lease_id).uses, 1)
        # missing consent: revoke consent for fresh new lease; no consume on denied.
        store.revoke("agent-a", "browser", "network.fetch")
        l2 = table.issue(agent="agent-a", cell="browser", capability="network.fetch", scope="cell:browser/network.fetch", ttl_s=60, issuer="owner", single_use=True)
        ck2 = make_capability_check(table, store, now=lambda: now[0], lease_id=l2.lease_id)
        self.assertEqual(ck2("agent-a", "T-1", "network.fetch", URL), "consent-revoked")
        self.assertEqual(table.get(l2.lease_id).uses, 0)

    def test_missing_consent_pending_expiry_boundary(self):
        d, now, table, store, lease = fixture(); self.addCleanup(d.cleanup)
        ck = make_capability_check(table, store, now=lambda: now[0], lease_id=lease.lease_id)
        self.assertEqual(ck("other", "T-1", "network.fetch", URL), "agent-mismatch")
        table2 = LeaseTable(clock=lambda: now[0])
        l3 = table2.issue(agent="other", cell="browser", capability="network.fetch", scope="cell:browser/network.fetch", ttl_s=60, issuer="owner")
        self.assertEqual(make_capability_check(table2, store, now=100.0, lease_id=l3.lease_id)("other", "T-1", "network.fetch", URL), "no-consent")
        self.assertEqual(table.get(lease.lease_id).uses, 0)
        now[0] = 160.0
        long = table.issue(agent="agent-a", cell="browser", capability="network.fetch", scope="cell:browser/network.fetch", ttl_s=3600, issuer="owner")
        self.assertEqual(make_capability_check(table, store, now=lambda: now[0], lease_id=long.lease_id)("agent-a", "T-1", "network.fetch", URL), "consent-expired")
        self.assertEqual(table.get(long.lease_id).uses, 0)
        self.assertEqual(table.get(lease.lease_id).uses, 0)

    def test_lease_expired_revoked_wrong_capability_and_unknown(self):
        d, now, table, store, lease = fixture(ttl=60, single=False); self.addCleanup(d.cleanup)
        ck = make_capability_check(table, store, now=lambda: now[0], lease_id=lease.lease_id)
        self.assertEqual(ck("agent-a", "T-1", "network.write", URL), "capability-mismatch")
        self.assertEqual(ck("agent-b", "T-1", "network.fetch", URL), "agent-mismatch")
        table.revoke(lease.lease_id)
        self.assertEqual(ck("agent-a", "T-1", "network.fetch", URL), "lease-revoked")
        self.assertEqual(table.get(lease.lease_id).uses, 0)
        l2 = table.issue(agent="agent-a", cell="browser", capability="network.fetch", scope="cell:browser/network.fetch", ttl_s=60, issuer="owner")
        now[0] = 160.0
        self.assertEqual(make_capability_check(table, store, now=now[0], lease_id=l2.lease_id)("agent-a", "T-1", "network.fetch", URL), "lease-expired")
        l3 = table.issue(agent="agent-a", cell="browser", capability="network.fetch", scope="cell:browser/network.fetch", ttl_s=3600, issuer="owner")
        self.assertEqual(make_capability_check(table, store, now=now[0], lease_id=l3.lease_id)("agent-a", "T-1", "network.fetch", URL), "consent-expired")
        self.assertEqual(make_capability_check(table, store, now="bad", lease_id=l2.lease_id)("agent-a", "T-1", "network.fetch", URL), "clock-unavailable")
        self.assertEqual(make_capability_check(table, store, now=100.0, lease_id="unknown")("agent-a", "T-1", "network.fetch", URL), "unknown-lease")

    def test_explicit_mapping_multiuse_and_replay(self):
        d, now, table, store, lease = fixture(single=False); self.addCleanup(d.cleanup)
        ck = make_capability_check(table, store, now=100.0, agent={("agent-a", "T-1"): lease.lease_id})
        self.assertIsNone(ck("agent-a", "T-1", "network.fetch", URL)); self.assertIsNone(ck("agent-a", "T-1", "network.fetch", URL))
        self.assertEqual(table.get(lease.lease_id).uses, 2)
        d2, now2, table2, store2, lease2 = fixture(); self.addCleanup(d2.cleanup)
        ck2 = make_capability_check(table2, store2, lease_id=lease2.lease_id, agent=lambda a, t: lease2.lease_id if t == "T-1" else None)
        self.assertEqual(ck2("agent-a", "T-2", "network.fetch", URL), "lease-required")
        self.assertEqual(table2.get(lease2.lease_id).uses, 0)
        self.assertIsNone(ck2("agent-a", "T-1", "network.fetch", URL))

    def test_bridge_calls_check_once_and_denial_never_fetches(self):
        d, now, table, store, lease = fixture(); self.addCleanup(d.cleanup)
        ck = make_capability_check(table, store, now=100.0, lease_id=lease.lease_id)
        calls = []
        def cap(*args): calls.append(args); return ck(*args)
        class Backend:
            name = "fake"
            def __init__(self): self.calls = 0
            def fetch(self, url, **kw):
                self.calls += 1; return {"ok": True, "status": 200, "text": "ok"}
        b = Backend()
        bridge = NetworkBridge(allowlist={"docs.example"}, backend=b, capability_check=cap)
        r = bridge.handle(BridgeRequest("fetch", "agent-a", "T-1", "network.fetch", URL))
        self.assertTrue(r.ok); self.assertEqual(b.calls, 1); self.assertEqual(len(calls), 1)
        r2 = bridge.handle(BridgeRequest("fetch", "agent-a", "T-1", "network.fetch", URL))
        self.assertFalse(r2.ok); self.assertEqual(r2.error_kind, "capability-denied"); self.assertEqual(b.calls, 1)
        self.assertEqual(len(calls), 2)

    def test_bridge_host_denied_before_consume_and_check_exception_typed(self):
        d, now, table, store, lease = fixture(); self.addCleanup(d.cleanup)
        ck = make_capability_check(table, store, now=100.0, lease_id=lease.lease_id)
        calls = []
        b = NetworkBridge(allowlist={"docs.example"}, capability_check=lambda *a: calls.append(a), backend=type("B", (), {"name": "never", "fetch": lambda *a, **k: self.fail("fetch occurred")})())
        r = b.handle(BridgeRequest("fetch", "agent-a", "T-1", "network.fetch", "https://evil.example/x"))
        self.assertEqual(r.error_kind, "host-not-allowed"); self.assertEqual(calls, [])
        self.assertEqual(table.get(lease.lease_id).uses, 0)

    def test_input_safety_and_no_ambig_borrow(self):
        d, now, table, store, lease = fixture(); self.addCleanup(d.cleanup)
        ck = make_capability_check(table, store, now=100.0, lease_id=lease.lease_id)
        self.assertIsNone(ck("agent-a", "T-1", "network.fetch", URL))
        self.assertEqual(table.get(lease.lease_id).uses, 1)
        self.assertEqual(ck("", "T-1", "network.fetch", URL), "capability-mismatch")
        self.assertEqual(ck("agent-a", "T-1", "network.fetch", URL), "lease-consumed")
        with self.assertRaises(ValueError): make_capability_check(table, store, cell="browser", capability="shell")


if __name__ == "__main__":
    unittest.main()
