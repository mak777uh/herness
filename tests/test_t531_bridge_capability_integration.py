"""T-531: real make_capability_check passed into NetworkBridge, FakeFetchBackend only."""
import tempfile
import unittest
from pathlib import Path

from core.bridge_capability import make_capability_check
from core.lease_consent import ConsentStore
from core.network_bridge import BridgeRequest, NetworkBridge
from core.web_search_facade import FakeFetchBackend
from core.web_tool_lease import LeaseTable

URL = "https://docs.example/path"
HTML = "<html><title>t</title><body><nav>menu</nav><p>Hello evidence.</p></body></html>"


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); self.addCleanup(self.td.cleanup)
        self.now = [100.0]
        self.table = LeaseTable(clock=lambda: self.now[0])
        self.store = ConsentStore(Path(self.td.name) / "consent.jsonl", clock=lambda: self.now[0])
        self.backend = FakeFetchBackend({URL: {"ok": True, "status": 200, "text": HTML}})
        self.lease = self.table.issue(agent="agent-1", cell="browser", capability="network.fetch", scope="agent:agent-1@cell:browser/network.fetch", ttl_s=30, issuer="owner", single_use=True)
        self.check = make_capability_check(self.table, self.store, now=100.0, lease_id=self.lease.lease_id)
        self.bridge = NetworkBridge(allowlist={"docs.example"}, backend=self.backend, capability_check=self.check)

    def call(self):
        return self.bridge.handle(BridgeRequest("fetch", "agent-1", "task-1", "network.fetch", URL))

    def test_no_consent_deny_allow_replay_denies_without_second_fetch(self):
        denied = self.call()
        self.assertEqual((denied.ok, denied.error_kind, self.backend.calls), (False, "capability-denied", []))
        self.assertEqual(self.table.get(self.lease.lease_id).uses, 0)
        self.store.grant("agent-1", "browser", "network.fetch", "owner-alice", ttl_s=30)
        allowed = self.call()
        self.assertTrue(allowed.ok); self.assertEqual(self.backend.calls, [URL]); self.assertEqual(self.table.get(self.lease.lease_id).uses, 1)
        replay = self.call()
        self.assertEqual((replay.ok, replay.error_kind, self.backend.calls), (False, "capability-denied", [URL]))
        self.assertEqual(self.table.get(self.lease.lease_id).uses, 1)

    def test_revoked_consent_and_refused_host_no_fetch(self):
        self.store.grant("agent-1", "browser", "network.fetch", "owner-alice", ttl_s=30)
        self.assertEqual(self.bridge.handle(BridgeRequest("fetch", "agent-1", "task-1", "network.fetch", "https://other.example/x")).error_kind, "host-not-allowed")
        self.assertEqual(self.table.get(self.lease.lease_id).uses, 0)
        self.store.revoke("agent-1", "browser", "network.fetch")
        self.assertEqual(self.call().error_kind, "capability-denied")
        self.assertEqual(self.backend.calls, [])
        self.assertEqual(self.table.get(self.lease.lease_id).uses, 0)

    def test_default_bridge_still_has_no_consent_adapter(self):
        b = NetworkBridge(allowlist={"docs.example"}, backend=self.backend)
        self.assertIsNone(b.capability_check)
        self.assertFalse(b.use_facade)


if __name__ == "__main__":
    unittest.main()
