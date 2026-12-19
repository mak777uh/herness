import unittest
from core.network_bridge import NetworkBridge, BridgeRequest, HttpFetchBackend, request_dict

class FakeFetcher:
    def __init__(self): self.calls=[]
    def __call__(self, url, *, max_bytes, timeout):
        self.calls.append((url, max_bytes, timeout))
        return {"ok": True, "status": 200, "kind": "ok", "text": "hello <data>", "url": url, "truncated": False}

class T484Tests(unittest.TestCase):
    def test_refuses_by_default(self):
        f=FakeFetcher(); b=NetworkBridge(backend=HttpFetchBackend(f))
        r=b.handle(BridgeRequest("fetch", "a1","T1","network.fetch","https://example.com/x"))
        self.assertFalse(r.ok); self.assertEqual(r.error_kind,"host-not-allowed"); self.assertEqual(f.calls, [])
    def test_capability_required(self):
        f=FakeFetcher(); b=NetworkBridge(allowlist={"example.com"}, backend=HttpFetchBackend(f))
        r=b.handle(BridgeRequest("fetch","a1","T1","", "https://example.com/x"))
        self.assertEqual(r.error_kind,"capability-required"); self.assertFalse(r.ok)
    def test_allowed_fetch_returns_data_only(self):
        f=FakeFetcher(); b=NetworkBridge(allowlist={"example.com"}, backend=HttpFetchBackend(f))
        r=b.handle(BridgeRequest("fetch","a1","T1","network.fetch","https://example.com/x", max_bytes=5000, timeout=5))
        self.assertTrue(r.ok); self.assertTrue(r.data_only); self.assertEqual(r.text,"hello <data>"); self.assertEqual(f.calls,[("https://example.com/x",5000,5)])
    def test_credentials_and_non_http_refused(self):
        f=FakeFetcher(); b=NetworkBridge(allowlist={"example.com"}, backend=HttpFetchBackend(f))
        for u in ("https://user:pw@example.com/", "file:///etc/passwd", "javascript:alert(1)", "ftp://example.com/"):
            r=b.handle(BridgeRequest("fetch","a1","T1","network.fetch",u)); self.assertFalse(r.ok); self.assertEqual(f.calls, [])
    def test_capability_checker_denies(self):
        f=FakeFetcher(); b=NetworkBridge(allowlist={"example.com"}, backend=HttpFetchBackend(f), capability_check=lambda *a: "lease-required")
        r=b.handle(BridgeRequest("fetch","a1","T1","network.fetch","https://example.com/")); self.assertEqual(r.error_kind,"capability-denied"); self.assertEqual(f.calls, [])
    def test_checker_exception_fails_closed(self):
        f=FakeFetcher(); b=NetworkBridge(allowlist={"example.com"}, backend=HttpFetchBackend(f), capability_check=lambda *a: 1/0)
        r=b.handle(BridgeRequest("fetch","a1","T1","network.fetch","https://example.com/")); self.assertEqual(r.error_kind,"capability-check-error")
    def test_status_op_and_unknown_op(self):
        b=NetworkBridge(); self.assertTrue(b.handle(BridgeRequest("status")).ok); self.assertEqual(b.handle(BridgeRequest("search","","","","")).error_kind,"unknown-op")
    def test_request_dict_and_max_bytes_clamped(self):
        rq=request_dict({"op":"fetch","url":"https://example.com/","capability":"network.fetch","max_bytes":999999999,"timeout":1,"agent_id":"a"}); self.assertEqual(rq.url,"https://example.com/")
        f=FakeFetcher(); b=NetworkBridge(allowlist={"example.com","EXAMPLE.com"}, backend=HttpFetchBackend(f))
        b.handle(rq); self.assertLessEqual(f.calls[0][1], 1_000_000); self.assertEqual(set(b.allowlist), {"example.com"})
    def test_backend_error_typed(self):
        class Boom:
            name="http"
            def fetch(self,*a,**k): raise OSError("x")
        r=NetworkBridge(allowlist={"example.com"}, backend=Boom()).handle(BridgeRequest("fetch","a","t","network.fetch","https://example.com/"))
        self.assertEqual(r.error_kind,"backend-error"); self.assertFalse(r.ok)
if __name__=="__main__": unittest.main()
