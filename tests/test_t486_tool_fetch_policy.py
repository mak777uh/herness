"""T-486 P0 negative test: ToolRouter.dispatch('fetch') cannot bypass destination policy.
Offline (no network; monkeypatch webfetch.fetch to detect accidental invocation)."""
from __future__ import annotations
import sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from core import tools
from core.tools import ToolRouter


class T486(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="t486-"))
        self.calls = []
        self.orig = tools.__dict__.get("_webfetch_cache")
        import core.webfetch as wf
        self.wf = wf; self.orig_fetch = wf.fetch
        def fake_fetch(url, max_bytes=0, timeout=0, *a, **k):
            self.calls.append((url, max_bytes, timeout))
            return wf.WebResult(url=url, status=200, kind="ok", text="fake")
        wf.fetch = fake_fetch
    def tearDown(self):
        self.wf.fetch = self.orig_fetch

    def test_non_allowlisted_destination_refused_before_webfetch(self):
        r = ToolRouter(self.root)
        out = r.dispatch("fetch", {"url": "https://evil.example/secret"})
        self.assertEqual(out.exit_code, 2); self.assertIn(b"DENIED", out.stderr)
        self.assertEqual(self.calls, [])  # no network attempt

    def test_internal_and_loopback_refused_by_default(self):
        r = ToolRouter(self.root)
        for url in ("http://127.0.0.1:8790/admin", "http://169.254.169.254/latest/meta-data", "file:///etc/passwd"):
            out = r.dispatch("fetch", {"url": url})
            self.assertNotEqual(out.exit_code, 0, url); self.assertEqual(self.calls, [], url)

    def test_default_egress_allowlist_host_permitted(self):
        r = ToolRouter(self.root)
        out = r.dispatch("fetch", {"url": "https://html.duckduckgo.com/html/?q=x", "max_bytes": 100, "timeout": 5})
        self.assertEqual(out.exit_code, 0); self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.calls[0][0], "https://html.duckduckgo.com/html/?q=x")

    def test_explicit_deny_policy_and_fail_closed(self):
        r = ToolRouter(self.root); r.fetch_policy = lambda url: False
        out = r.dispatch("fetch", {"url": "https://html.duckduckgo.com/"})
        self.assertEqual(out.exit_code, 2); self.assertEqual(self.calls, [])
        r.fetch_policy = lambda url: (_ for _ in ()).throw(RuntimeError("boom"))
        out = r.dispatch("fetch", {"url": "https://html.duckduckgo.com/"})
        self.assertEqual(out.exit_code, 2); self.assertEqual(self.calls, [])

    def test_missing_host_refused(self):
        r = ToolRouter(self.root)
        out = r.dispatch("fetch", {"url": "not a url"})
        self.assertEqual(out.exit_code, 2); self.assertEqual(self.calls, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
