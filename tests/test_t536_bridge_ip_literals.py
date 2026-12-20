"""T-536: special IP literal exact ALLOW host still refused BEFORE backend."""
import unittest
from core.network_bridge import BridgeRequest, NetworkBridge
from core.web_search_facade import FakeFetchBackend


class SpecialIPLiteralTests(unittest.TestCase):
    def test_private_loopback_linklocal_reserved_ipv4_ipv6_never_backend(self):
        cases = [
            ("http://169.254.169.254/latest/meta-data/", "169.254.169.254"),
            ("http://127.0.0.1/admin", "127.0.0.1"),
            ("http://10.0.0.1/private", "10.0.0.1"),
            ("http://192.168.1.1/private", "192.168.1.1"),
            ("http://[::1]/local", "::1"),
            ("http://[fe80::1]/link", "fe80::1"),
            ("http://0.0.0.0/unspecified", "0.0.0.0"),
            ("https://[::ffff:127.0.0.1]/mapped", "::ffff:127.0.0.1"),
            ("https://[fc00::1]/unique-local", "fc00::1"),
            ("https://[ff02::1]/multicast", "ff02::1"),
            ("https://[2001:db8::1]/documentation", "2001:db8::1"),
        ]
        for url, host in cases:
            for opt in (False, True):
                with self.subTest(url=url, allow_facade=opt):
                    be = FakeFetchBackend({url: {"ok": True, "status": 200, "text": "SHOULD NOT FETCH"}})
                    calls = []
                    def cap(*a): calls.append(a); return None
                    bridge = NetworkBridge(allowlist={host}, backend=be, capability_check=cap, use_facade=opt)
                    r = bridge.handle(BridgeRequest("fetch", "agent", "task", "network.fetch", url))
                    self.assertFalse(r.ok); self.assertEqual(r.error_kind, "blocked-ip")
                    self.assertEqual(be.calls, []); self.assertEqual(calls, [])

    def test_public_literal_if_explicitly_allowed_is_not_private(self):
        url = "http://8.8.8.8/no-actual-network"
        be = FakeFetchBackend({url: {"ok": True, "status": 200, "text": "stub"}})
        bridge = NetworkBridge(allowlist={"8.8.8.8"}, backend=be)
        r = bridge.handle(BridgeRequest("fetch", "agent", "task", "network.fetch", url))
        self.assertTrue(r.ok); self.assertEqual(be.calls, [url])


if __name__ == "__main__":
    unittest.main()
