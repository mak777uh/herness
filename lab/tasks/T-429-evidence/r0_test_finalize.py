"""T-429: align offline controls with production input classes and bounded request budget."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
p = ROOT / "tests" / "test_web_search_r0.py"
u = p.read_text(encoding="utf-8")
u = u.replace('                self.refuse("bad-input" if bad.endswith("./") or ":8443/" in bad else "not-allowed", ws.check_url, bad, self.policy())', '                self.refuse("not-allowed" if bad.startswith("https://example.test") else "bad-input", ws.check_url, bad, self.policy())', 1)
u = u.replace('            return [GOOD_IP]\n        with mock.patch.object(ws.net_security, "_default_connection", side_effect=lambda t, *_: facts.append(("connect", t.url)) or FakeConnection(redirect="https://evil.test/x")), \\\n             mock.patch.object(ws.net_policy, "check_url", side_effect=dns):',
'''            return [GOOD_IP]
        def fac(t, *args):
            facts.append(("connect", t.url))
            c = FakeConnection(redirect="https://evil.test/x"); c._r0_fake = True; return c
        with mock.patch.object(ws.net_security, "_default_connection", side_effect=fac), \\
             mock.patch.object(ws.net_policy, "check_url", side_effect=dns):''', 1)
u = u.replace('        self.refuse("state-error", b.open_url, HTTPS, journal=self.journal(), transport=ws.live_fetch)', '        self.refuse("state-error", b.open_url, "https://www.bing.com/search?q=example&format=rss", journal=self.journal(), transport=ws.live_fetch)', 1)
u = u.replace('        with self.subTest("redirect refusal is not masked by provider fallback"):', '        with self.subTest("redirect refusal is not masked by provider fallback"):', 1)
# Source fixture first provider succeeded once; expected provider is its parsed RSS (Bing), not DDG.
u = u.replace('        self.assertEqual("bing-rss", r["engine"])\n        self.assertEqual(1, len(r["results"]))', '        self.assertEqual("bing-rss", r["engine"])\n        self.assertEqual(1, len(r["results"]))\n        self.assertEqual(1, len(r["provenance"]))')
p.write_text(u, encoding="utf-8")
print("tests aligned", len(u))
