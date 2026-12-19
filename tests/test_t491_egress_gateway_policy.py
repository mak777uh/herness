"""T-491: unified fail-closed egress gateway policy tests — separate robots/provider terms/destination gates, policy refusal terminal (fallback never hides it). No network."""
from __future__ import annotations
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from core import egress_gateway_policy as g
from core.web_egress_policy import EgressPolicy


def pol(allow=("example.org",)):
    return EgressPolicy(allowlist=tuple(allow), require_peer=False)


class T491(unittest.TestCase):
    def test_categories_and_unknown_category(self):
        for cat in ("http", "browser", "provider", "redirect"):
            r = g.gateway_check(category=cat, url="https://example.org/x", policy=pol())
            self.assertTrue(r.allowed, r)
        r = g.gateway_check(category="ftp-relay", url="https://example.org/x", policy=pol())
        self.assertFalse(r.allowed); self.assertEqual(r.code, "category_not_allowed")

    def test_destination_allowlist_fail_closed_and_fallback_terminal(self):
        r = g.gateway_check(category="http", url="https://nope.example/x", policy=pol())
        self.assertFalse(r.allowed); self.assertIn(r.code, ("host_not_allowed", "blocked_ip", "peer_required", "peer_mismatch"))
        fb = g.fallback_policy(r)
        self.assertFalse(fb["fallback_allowed"]); self.assertTrue(fb["terminal"])
        r2 = g.gateway_check(category="http", url="https://example.org/x", policy=pol())
        self.assertTrue(g.fallback_policy(r2)["fallback_allowed"])

    def test_robots_unknown_5xx_not_permission(self):
        r = g.gateway_check(category="browser", url="https://example.org/x", policy=pol(), robots={"status": 200, "text": None, "path": "/x"})
        self.assertFalse(r.allowed); self.assertEqual(r.code, "robots_unavailable")
        r = g.gateway_check(category="browser", url="https://example.org/x", policy=pol(), robots={"status": 503, "text": "User-agent: *\nAllow: /", "path": "/x"})
        self.assertFalse(r.allowed); self.assertEqual(r.code, "robots_unavailable")
        r = g.gateway_check(category="browser", url="https://example.org/x", policy=pol(), robots={"status": 200, "text": "User-agent: *\nDisallow: /private", "path": "/private/x"})
        self.assertFalse(r.allowed); self.assertEqual(r.code, "robots_disallowed")
        r = g.gateway_check(category="browser", url="https://example.org/x", policy=pol(), robots={"status": 200, "text": "User-agent: *\nDisallow: /private", "path": "/public"})
        self.assertTrue(r.allowed, r)

    def test_provider_terms_separate_from_robots_and_allowlist(self):
        terms_no = g.gateway_check(category="provider", url="https://example.org/search", policy=pol(), provider_terms={"allowed": False, "provider": "x"})
        self.assertFalse(terms_no.allowed); self.assertEqual(terms_no.code, "terms_not_allowed")
        terms_yes = g.gateway_check(category="provider", url="https://example.org/search", policy=pol(), provider_terms={"allowed": True})
        self.assertTrue(terms_yes.allowed)
        # robots refusal is not hidden by terms allowed; terms refusal is not hidden by robots allowed
        comb = g.gateway_check(category="browser", url="https://example.org/x", policy=pol(), provider_terms={"allowed": True}, robots={"status": 200, "text": "User-agent: *\nDisallow: /", "path": "/x"})
        self.assertFalse(comb.allowed); self.assertEqual(comb.code, "robots_disallowed")
        comb2 = g.gateway_check(category="browser", url="https://example.org/x", policy=pol(), provider_terms={"allowed": False}, robots={"status": 200, "text": "User-agent: *\nAllow: /", "path": "/x"})
        self.assertFalse(comb2.allowed); self.assertEqual(comb2.code, "terms_not_allowed")

    def test_robots_parser(self):
        ok, code = g.robots_allows_path("User-agent: *\nDisallow: /a\nAllow: /a/public", "/a/public/doc")
        self.assertTrue(ok, code)
        ok, code = g.robots_allows_path("User-agent: *\nDisallow: /a", "/a/private")
        self.assertFalse(ok); self.assertEqual(code, "robots_disallowed")
        ok, code = g.robots_allows_path("User-agent: herness\nDisallow: /", "/anything", user_agent="herness")
        self.assertFalse(ok)
        ok, code = g.robots_allows_path(None, "/"); self.assertFalse(ok); self.assertEqual(code, "robots_unavailable")


if __name__ == "__main__":
    unittest.main(verbosity=2)
