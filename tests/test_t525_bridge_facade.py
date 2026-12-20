"""T-525 NetworkBridge opt-in facade integration tests (offline fake backend only)."""
from __future__ import annotations
import unittest
from core.network_bridge import NetworkBridge, BridgeRequest, Backend, HttpFetchBackend
from core.web_search_facade import FakeFetchBackend

URL = "https://docs.example/search?q=herness"
HTML = "<html><head><title>Result</title></head><body><nav>nav</nav><script>evil()</script><p>Reliable content.</p></body></html>"


def req(url=URL, agent="a", task="t", cap="network.fetch", **kw):
    return BridgeRequest("fetch", agent, task, kw.pop("capability", cap), kw.pop("url", url), **kw)


class BridgeFacadeTests(unittest.TestCase):
    def test_default_bridge_path_unchanged(self):
        saved = []
        class Legacy:
            name = "legacy"
            def fetch(self, url, **kw):
                saved.append(url); return {"ok": True, "status": 200, "kind": "ok", "text": "<p>raw legacy</p>"}
        b = NetworkBridge(allowlist={"docs.example"}, backend=Legacy())
        self.assertFalse(b.use_facade)
        r = b.handle(req())
        self.assertEqual((r.ok, r.text, r.backend), (True, "<p>raw legacy</p>", "legacy"))
        self.assertEqual(saved, [URL])
        b2 = NetworkBridge(allowlist={"docs.example"}, backend=Legacy(), use_facade="true")
        self.assertFalse(b2.use_facade)

    def test_opt_in_facade_extracts_cleans_and_no_inner_recursion(self):
        be = FakeFetchBackend({URL: {"ok": True, "status": 200, "text": HTML}})
        calls = [0]; originals = [NetworkBridge.handle]; handle = NetworkBridge.handle
        def counted(self, request):
            calls[0] += 1
            if calls[0] > 2: raise RuntimeError("recursive handle")
            return handle(self, request)
        b = NetworkBridge(allowlist={"docs.example"}, backend=be, use_facade=True)
        try:
            NetworkBridge.handle = counted
            r = b.handle(req())
        finally:
            NetworkBridge.handle = originals[0]
        self.assertTrue(r.ok, r); self.assertEqual(calls[0], 1)
        self.assertIn("Reliable content", r.text); self.assertNotIn("evil()", r.text); self.assertNotIn("nav", r.text)
        self.assertTrue(r.data_only); self.assertTrue(r.backend.startswith("facade:"), r.backend)
        self.assertEqual(be.calls, [URL])

    def test_opt_in_policy_checks_once_and_no_backend_call_on_refusals(self):
        be = FakeFetchBackend({URL: {"ok": True, "status": 200, "text": HTML}})
        seen = []
        def cap(a, t, c, u): seen.append((a,t,c,u))
        b = NetworkBridge(allowlist={"docs.example"}, backend=be, capability_check=cap, use_facade=True)
        self.assertTrue(b.handle(req()).ok); self.assertEqual(len(seen), 1)
        be2 = FakeFetchBackend({URL: {"ok": True, "status": 200, "text": HTML}})
        b2 = NetworkBridge(allowlist={"docs.example"}, backend=be2, capability_check=lambda *a: "lease-required", use_facade=True)
        r = b2.handle(req()); self.assertEqual((r.ok, r.error_kind), (False, "capability-denied")); self.assertEqual(be2.calls, [])
        for kwargs, code in (({"url": "https://other.example/x"}, "host-not-allowed"), ({"capability": "network.write"}, "capability-required"), ({"url": "file:///x"}, "bad-url")):
            b3 = NetworkBridge(allowlist={"docs.example"}, backend=be, use_facade=True)
            r = b3.handle(req(**kwargs))
            self.assertFalse(r.ok); self.assertEqual(r.error_kind, code, r)
        self.assertEqual(be.calls, [URL])

    def test_private_ip_literal_allowlisted_blocked_by_facade_before_fetch(self):
        u = "http://127.0.0.1/admin"
        be = FakeFetchBackend({u: {"ok": True, "status": 200, "text": HTML}})
        b = NetworkBridge(allowlist={"127.0.0.1"}, backend=be, use_facade=True)
        r = b.handle(req(url=u))
        self.assertFalse(r.ok); self.assertEqual(r.error_kind, "blocked-ip"); self.assertEqual(be.calls, [])

    def test_failed_inner_result_is_not_success_and_backend_errors_typed(self):
        be = FakeFetchBackend({URL: {"ok": False, "status": 404, "kind": "not_found", "text": ""}})
        r = NetworkBridge(allowlist={"docs.example"}, backend=be, use_facade=True).handle(req())
        self.assertFalse(r.ok)
        class Boom:
            name = "boom"
            def fetch(self, *a, **kw): raise OSError("offline")
        r = NetworkBridge(allowlist={"docs.example"}, backend=Boom(), use_facade=True).handle(req())
        self.assertFalse(r.ok); self.assertEqual(r.error_kind, "backend-error")

    def test_facade_changes_no_arg_exception_refused(self):
        class Mismatch:
            name = "mismatch"
            def fetch(self, *a, **kw): return {"ok": True, "status": 200, "text": HTML}
        from core import web_search_facade as sf
        original = sf.search_or_fetch
        def weird(*a, **k):
            return original(*a, **k, max_bytes=1)
        sf.search_or_fetch = weird
        try:
            r = NetworkBridge(allowlist={"docs.example"}, backend=Mismatch(), use_facade=True).handle(req())
        finally:
            sf.search_or_fetch = original
        self.assertFalse(r.ok); self.assertEqual(r.error_kind, "facade-error")


if __name__ == "__main__":
    unittest.main()
