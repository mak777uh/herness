"""T-488: browser_search challenge => typed refusal, no bypass/retry/fallback (pure tests, fake MCP client)."""
from __future__ import annotations
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from core import browser_search as bs


class FakeClient:
    """MCP client double: never touches network; returns fixed page/link payload."""
    calls = []
    def __init__(self, args, cwd=None): self.args = args; self.closed = False
    def initialize(self): pass
    def call(self, name, params):
        FakeClient.calls.append(name)
        if name == "browser_navigate":
            return {}
        if name == "browser_evaluate":
            fn = params.get("function", "")
            if "querySelectorAll" in fn:
                import json
                return {"content": [{"type": "text", "text": json.dumps([{"h": "https://nixos.org/x", "t": "NixOS release notes 2026"}] * 2)}]}
            return {"content": [{"type": "text", "text": "Verify you are human — CAPTCHA challenge"}]}
        return {}
    def close(self): self.closed = True


class T488(unittest.TestCase):
    def test_challenge_page_detection(self):
        self.assertTrue(bs.is_challenge_page("Please solve the CAPTCHA"))
        self.assertTrue(bs.is_challenge_page("Verify you are human"))
        self.assertFalse(bs.is_challenge_page("NixOS release notes — normal result page"))

    def test_search_challenge_returns_refused_without_fallback(self):
        FakeClient.calls = []
        old_client = bs.MCPClient; old_enabled = bs.net_security.browser_cdp_enabled
        bs.MCPClient = FakeClient; bs.net_security.browser_cdp_enabled = lambda: True
        try:
            r = bs.search("nixos", "ddg", limit=5, wait=0.01)
        finally:
            bs.MCPClient = old_client; bs.net_security.browser_cdp_enabled = old_enabled
        self.assertEqual(r.kind, "refused")
        self.assertIn("challenge_requires_owner_consent", r.note)
        self.assertEqual(r.hits, [])
        # one navigation attempt, no retry/fallback engine calls
        self.assertEqual(FakeClient.calls.count("browser_navigate"), 1)
        self.assertEqual([c for c in FakeClient.calls if "fallback" in c or "retry" in c], [])

    def test_search_requires_cdp_opt_in(self):
        old_enabled = bs.net_security.browser_cdp_enabled
        bs.net_security.browser_cdp_enabled = lambda: False
        try:
            r = bs.search("x", "ddg")
        finally:
            bs.net_security.browser_cdp_enabled = old_enabled
        self.assertEqual(r.kind, "error"); self.assertIn("CDP explicit opt-in required", r.note)


if __name__ == "__main__":
    unittest.main(verbosity=2)
