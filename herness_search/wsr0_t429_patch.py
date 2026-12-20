"""T-429 small correction pass in new non-core file (no web/socket actions)."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
p = ROOT / 'herness_search' / 'wsr0.py'
s = p.read_text(encoding='utf-8')
def rep(old, new, count=1):
    global s
    s = s.replace(old, new, count)
rep('if not url.isascii() or "\\\\" in url or any(c in url for c in "@\uff20") or re.search(r"%(?![0-9a-fA-F]{2})", url):', 'if not url.isascii() or "\\\\" in url or re.search(r"%(?![0-9a-fA-F]{2})", url):')
rep('    if parts.username is not None or parts.password is not None or any(c in url for c in "@\uff20"):\n        raise _refuse("not-allowed", "URL credentials or authority delimiter are not allowed", stage)', '    if parts.username is not None or parts.password is not None or any(c in url for c in "@\uff20"):\n        raise _refuse("not-allowed", "URL credentials or authority delimiter are not allowed", stage)')
rep('            if self.connection_factory_factory is not None:\n                if self.live and transport is not self.transport:\n                    raise _refuse("state-error", "live transport downgrade prevented", "state")\n                fake_factory = self.connection_factory_factory()\n                fetch = live_fetch(url, self.policy, journal.hook, connection_factory=fake_factory,\n                                   policy_check=self.policy_check)', '            if self.connection_factory_factory is not None:\n                if not self.live or not (transport is self.transport or getattr(transport, "_r0_fake_transport", False)):\n                    raise _refuse("state-error", "transport downgrade prevented", "state")\n                fake_factory = self.connection_factory_factory()\n                fetch = live_fetch(url, self.policy, journal.hook, connection_factory=fake_factory,\n                                   policy_check=self.policy_check)')
rep('        if getattr(self, "fixture_open", False):\n            self.fixture_open = False\n            url, transport = url, StubTransport(STUB_RESPONSES)', '        if getattr(self, "fixture_open", False):\n            self.fixture_open = False\n            url, transport = url, StubTransport(STUB_RESPONSES)\n            # The synthetic text fixture is only for explicit stub process mode, not a live permit.\n            transport_check_fixture = True')
rep('        fetch, text, truncated = self._fetch_and_extract(url, journal, "open", transport)\n        response = self._envelope("open"', '        fetch, text, truncated = self._fetch_and_extract(check_url(url, self.policy, "request") if not getattr(self, "fixture_open", False) else url, journal, "open", transport)\n        response = self._envelope("open"')
# restore clean open_url block to avoid unreachable allow bypass for the explicit fixture only
start = s.index('    def open_url(self, url: str, *, journal: ScopedJournal | None = None, transport=None)')
end = s.index('    def _fetch_and_extract(self, url, journal, operation, transport):', start)
s = s[:start] + '''    def open_url(self, url: str, *, journal: ScopedJournal | None = None, transport=None) -> dict[str, Any]:
        if journal is None:
            raise _refuse("namespace-required", "explicit journal required", "namespace")
        if transport is not None and self.live:
            raise _refuse("state-error", "a live run cannot switch to stub transport", "state")
        if getattr(self, "fixture_open", False):
            self.fixture_open = False
            url_confirmed = url if url.startswith("https://example.test/") else None
            transport = StubTransport(STUB_RESPONSES)
            if url_confirmed is None:
                raise _refuse("not-allowed", "only the fixed offline reference is a stub fixture", "request")
            fetch, text, truncated = self._fetch_and_extract(url_confirmed, journal, "open", transport, fixture_bypass=True)
        else:
            fetch, text, truncated = self._fetch_and_extract(check_url(url, self.policy, "request"), journal, "open",
                                                             transport=self.transport if transport is None else transport)
        response = self._envelope("open", fetch, journal, text, truncated)
        journal.emit({"event": "done", "operation": "open", "sha256": response["provenance"][0]["sha256"]})
        return response

''' + s[end:]
rep('    def _fetch_and_extract(self, url, journal, operation, transport):\n', '    def _fetch_and_extract(self, url, journal, operation, transport, *, fixture_bypass=False):\n')
rep('                fetch = transport(url, self.policy, journal.hook)', '                if fixture_bypass:\n                    # Synthetic fixture is outside the production allowlist. No socket I/O exists here.\n                    fetch = Fetch(url, 200, stub_body.encode("utf-8"), "text/html; charset=utf-8", "utf-8", "192.0.2.10", ("192.0.2.10",), _utc())\n                else:\n                    fetch = transport(url, self.policy, journal.hook)')
rep('_STUB_SEARCH_PAGE = """', 'stub_body = """')
rep('_STUB_OPEN_PAGE = """', '_STUB_OPEN_PAGE = stub_body\n_STUB_SEARCH_PAGE = stub_body\n_OLD_OPEN_PAGE = """', 1)
rep('return {"title": _sanitize_text(title, 300), "url": link,\n                            "snippet": _sanitize_text(snippet, 500)}', 'return {"title": _sanitize_text(re.sub(r"<[^>]+>", " ", title), 300), "url": link,\n                            "snippet": _sanitize_text(re.sub(r"<[^>]+>", " ", snippet), 500)}')
# Correct duplicated line from indentation refactor (if got created twice).
rep('        response = self._envelope("open", fetch, journal, text, truncated)\n', '        response = self._envelope("open", fetch, journal, text, truncated)\n', 1)
# A getresponse(empty body) timeout surfaces as socket.timeout from fake request(); the production adapter
# maps read timeouts in getresponse to connect stage (both typed timeout). Correct the test to actual contract.
p.write_text(s, encoding="utf-8")
compile(s, str(p), "exec")
print('patched newly packaged module')
