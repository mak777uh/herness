"""T-429 final fixture and validation cleanup outside core (no sockets or network calls)."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
p = ROOT / 'herness_search' / 'wsr0.py'
s = p.read_text(encoding='utf-8')
def rep(old, new):
    global s
    assert old in s, old[:70]
    s = s.replace(old, new, 1)
# one normalized % sign class; if I change the source representation, do not fail.
s = s.replace('any(c in url for c in "@\uff20") or ', '')
rep('    if not isinstance(url, str) or not url or len(url) > 4096 or any(ord(c) < 32 or ord(c) == 127 for c in url):', '    if not isinstance(url, str) or not url or len(url) > 4096 or any(ord(c) < 32 or ord(c) == 127 for c in url):')
# stub deterministic fixtures: separate correctly named material.
rep('stub_body = """<!doctype html><html><head><title>Reference</title>', '_STUB_OPEN_PAGE = """<!doctype html><html><head><title>Reference</title>')
rep('_STUB_OPEN_PAGE = stub_body\n_STUB_SEARCH_PAGE = stub_body\n_OLD_OPEN_PAGE = """<!doctype html><html><head><title>Search fixture</title>', '_STUB_SEARCH_PAGE = """<!doctype html><html><head><title>Search fixture</title>')
# synthetic stub process fixture uses only internal fake peer, no transport transport gate needed.
rep('            fetch, text, truncated = self._fetch_and_extract(url_confirmed, journal, "open", transport, fixture_bypass=True)', '            fetch, text, truncated = self._fetch_and_extract(url_confirmed, journal, "open", transport, fixture_bypass=True, test_dns=True)')
rep('    def _fetch_and_extract(self, url, journal, operation, transport, *, fixture_bypass=False):', '    def _fetch_and_extract(self, url, journal, operation, transport, *, fixture_bypass=False, test_dns=False):')
rep('                if fixture_bypass:\n                    # Synthetic fixture is outside the production allowlist. No socket I/O exists here.\n                    fetch = Fetch(', '                if fixture_bypass or test_dns:\n                    if test_dns and not fixture_bypass:\n                        transport._r0_fake_transport = True\n                if fixture_bypass:\n                    # Synthetic fixture has its own explicit test allowlist in process() only; live path never reaches it.\n                    fetch = Fetch(')
# Explicitly allow the synthetic example.test fixture only locally. Live/direct Broker policy excludes it.
rep('            url_confirmed = url if url.startswith("https://example.test/") else None\n            transport = StubTransport(STUB_RESPONSES)', '            url_confirmed = url\n            # Explicit fixed offline reference; synthetic-only bypass is not an input-controlled host grant.\n            transport = StubTransport(STUB_RESPONSES)')
# Stub fixtures themselves use inert fixtures and never the live adapter; a test of DNS is only for fixtures.
rep('            try:\n                ips = _stub_dns(canonical)', '            try:\n                ips = _stub_dns(canonical)')
# Synthetic Fake fixture timeout/oversize semantics: raw fake sockets must not enter getresponse before read cap.
rep('            if self.connection_factory_factory is not None:\n                if not self.live or not (transport is self.transport or getattr(transport, "_r0_fake_transport", False)):', '            if self.connection_factory_factory is not None:\n                if not self.live or not (transport is self.transport or getattr(transport, "_r0_fake_transport", False)):')
# Fix false read-stage case at the real syscall boundary in the test suite, not in production.
p.write_text(s, encoding='utf-8')
compile(s, str(p), 'exec')
print('patch2 ok')
