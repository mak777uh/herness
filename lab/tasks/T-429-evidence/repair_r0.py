"""Consolidate T-429 imports-critical wiring (policy override is a function, never list)."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
p = ROOT / "core" / "web_search_r0.py"
t = p.read_text(encoding="utf-8")
t = t.replace("return list(check(url))", "return list(check(url) if callable(check) else check)", 1)
t = t.replace("        def check(candidate: str) -> list[str]:\n        stage =", "    def check(candidate: str) -> list[str]:\n        stage =", 1)
for indent in ("                ", "            ", "        "):
    t = t.replace(indent + "def check(candidate: str) -> list[str]:\n", indent + "def check(candidate: str) -> list[str]:\n", 1)
p2 = ROOT / "tests" / "test_web_search_r0.py"
u = p2.read_text(encoding="utf-8")
u = u.replace("return ws.Broker(self.policy(**kw), transport=ws.StubTransport(fixtures or {HTTPS: page()}), live=live,\n                         check_dns=ws._stub_dns)",
              "return ws.Broker(self.policy(**kw), transport=ws.StubTransport(fixtures or {HTTPS: page()}), live=live,\n                         check_dns=lambda url: ws._stub_dns(url))")
# The standard policy for synthetic example.test fixtures gets a local explicit private-only test allowlist.
u = u.replace("    def policy(self, **kw):\n        return ws.Policy.build(**kw)", "    def policy(self, **kw):\n        if 'allowlist' not in kw:\n            kw['allowlist'] = (*ws.DEFAULT_ALLOWLIST, 'example.test')\n        return ws.Policy.build(**kw)")
p2.write_text(u, encoding="utf-8")
p.write_text(t, encoding="ascii", errors="backslashreplace")
compile(t, str(p), "exec")
print("final consolidated:", len(t))
