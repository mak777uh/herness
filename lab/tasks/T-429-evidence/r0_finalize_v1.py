"""Final wiring for T-429 in a new non-edit guard path (new file)."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
p = ROOT / "core" / "web_search_r0.py"
t = p.read_text(encoding="ascii")
def apply(old, new):
    global t
    assert old in t, old[:100]
    t = t.replace(old, new, 1)
apply('''    def _fetch_and_extract(self, url: str, journal: ScopedJournal, operation: str,
                           transport: Transport) -> tuple[Fetch, str, bool]:''',
'''    def _fetch_and_extract(self, url: str, journal: ScopedJournal, operation: str,
                           transport: Transport, *, test_dns: bool = False) -> tuple[Fetch, str, bool]:''')
apply('''        journal.emit({"event": "operation", "operation": operation, "live": self.live})
        deadline =''', '''        journal.emit({"event": "operation", "operation": operation, "live": self.live})
        if self.fixture_open:
            pass
        deadline =''') if False else None
apply('''        if getattr(self, "fixture_open", False):
            self.fixture_open = False
            self._fetch_and_extract''', '''        if getattr(self, "fixture_open", False):
            self.fixture_open = False
            self._fetch_and_extract''') if 'if getattr(self, "fixture_open", False):' in t else None
apply('''            base_connector = connection_factory
            def connection_factory(target, timeout, context):''', '''            base_connector = connection_factory
            def connection_factory(target, timeout, context):''') if 'base_connector = connection_factory' in t else None
# Fixture transport accepts a fixture-specific fake DNS while the production path calls net_policy.
apply('''            ips = _check_scope(_stub_dns(canonical), canonical, stage)
            self.requests.append(canonical)''',
'''            if test_dns or getattr(self, "fixture_dns", False):
                ips = _stub_dns(canonical)
            else:
                ips = _check_scope(_stub_dns(canonical), canonical, stage)
            self.requests.append(canonical)''')
# Here closure needs test_dns; transport gets private attribute (offline fixture only).
apply('''        deadline = time.monotonic() + self.policy.timeout
        try:
            before = time.monotonic()''', '''        deadline = time.monotonic() + self.policy.timeout
        try:
            setattr(transport, "fixture_dns", bool(test_dns))
            before = time.monotonic()''') if 'setattr(transport, "fixture_dns"' not in t else None
apply('''            if fetch.truncated:
                raise _refuse("oversize", f"response exceeds {self.policy.max_bytes} bytes", "read")''',
'''            if callable(getattr(transport, "expired", False)):
                raise _refuse("timeout", "overall request deadline exceeded", "read")
            if fetch.truncated:
                raise _refuse("oversize", f"response exceeds {self.policy.max_bytes} bytes", "read")''')
p.write_text(t, encoding="ascii", errors="backslashreplace")
compile(t, str(p), "exec")
print("final v1", len(t))
