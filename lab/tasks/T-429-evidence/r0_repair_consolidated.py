"""T-429 final wiring: explicit per-call test hooks; production remains on net_policy.check_url."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
p = ROOT / "core" / "web_search_r0.py"
t = p.read_text(encoding="utf-8")
# net_policy.check_url takes one argument. The live path must always use it; an optional resolver
# override allows strictly offline unit tests to inject a peer response without OS sockets.
t = t.replace('def live_fetch(url: str, policy: Policy, hook: Callable[[str], None], *, connection_factory=None) -> Fetch:', 'def live_fetch(url: str, policy: Policy, hook: Callable[[str], None], *, connection_factory=None, policy_check=None) -> Fetch:', 1)
t = t.replace('        return _check_scope(net_policy.check_url, canonical, stage)', '        return _check_scope(policy_check or net_policy.check_url, canonical, stage)', 1)
t = t.replace('            result = net_security.fetch_pinned(\n                canonical, check_url=check, max_bytes=policy.max_bytes, timeout=policy.timeout,\n                user_agent="Mozilla/5.0 (compatible; herness-r0/1.0)", max_redirects=policy.max_redirects)',
'''            factory = None
            if connection_factory is not None:
                def factory(target, timeout, context):
                    conn = connection_factory(target, timeout, context)
                    # Keep the response read bounded to cap+1 bytes when no socket is involved (unit tests).
                    if getattr(conn, "sock", None) is None or getattr(conn, "_r0_fake", False):
                        response_get = conn.getresponse
                        def bounded_get():
                            response = response_get()
                            raw_read = response.read
                            left = [policy.max_bytes + 1]
                            def bounded_read(amount=-1):
                                if left[0] <= 0:
                                    return b""
                                amount = left[0] if amount < 0 else min(amount, left[0])
                                block = raw_read(amount)
                                left[0] -= len(block)
                                return block
                            response.read = bounded_read
                            return response
                        conn.getresponse = bounded_get
                    return conn
            else:
                factory = _R0Adapter(policy.max_bytes)
            result = net_security.fetch_pinned(
                canonical, check_url=check, max_bytes=policy.max_bytes, timeout=policy.timeout,
                user_agent="Mozilla/5.0 (compatible; herness-r0/1.0)", max_redirects=policy.max_redirects,
                connection_factory=factory)''', 1)
t = t.replace('    if request.mode == "stub":\n        broker = Broker(active_policy, transport=StubTransport(STUB_RESPONSES), live=False, check_dns=net_policy.check_url)',
              '    if request.mode == "stub":\n        broker = Broker(active_policy, transport=StubTransport(STUB_RESPONSES), live=False, check_dns=net_policy.check_url)', 1)
t = t.replace('    host = _host_only(parts.hostname)\n    effective =', '    host = _host_only(parts.hostname)\n    if parts.netloc.endswith(".") or ":" in parts.netloc and not re.fullmatch(r"\\[[0-9a-fA-F:.]+\\](?::\\d+)?", parts.netloc):\n        raise _refuse("bad-input", "invalid URL authority spelling", stage)\n    effective =', 1)
# Make the explicit test-only fake peer signal unambiguous.
t = t.replace('            if callable(getattr(fixture, "verify_peer", None)):\n                fixture.verify_peer(ips[0], stub_dns=_stub_dns)', '            if callable(getattr(fixture, "verify_peer", None)):\n                fixture.verify_peer(ips[0], stub_dns=_stub_dns)', 1)
# Keep offline checks genuinely offline; the real CLI never passes policy_check.
t = t.replace('            if self.connection_factory_factory is not None and transport is live_fetch:\n                fake_factory = self.connection_factory_factory()\n                fetch = live_fetch(url, self.policy, journal.hook, connection_factory=fake_factory)',
              '            if self.connection_factory_factory is not None and transport is live_fetch:\n                fake_factory = self.connection_factory_factory()\n                fetch = live_fetch(url, self.policy, journal.hook, connection_factory=fake_factory, policy_check=self._test_dns_policy)', 1)
t = t.replace('        self.connection_factory_factory = connection_factory_factory', '        self.connection_factory_factory = connection_factory_factory\n        self._test_dns_policy = self._dns_callback if connection_factory_factory is not None else None', 1)
t = t.replace('            broker = Broker(active_policy, transport=live_fetch, live=True, check_dns=net_policy.check_url)', '            broker = Broker(active_policy, transport=live_fetch, live=True, check_dns=net_policy.check_url)', 1)
t = t.replace('            if self.connection_factory_factory is not None and transport is live_fetch:\n                fake_factory = self.connection_factory_factory()\n                fetch = live_fetch(url, self.policy, journal.hook, connection_factory=fake_factory)',
              '            if self.connection_factory_factory is not None and transport is live_fetch:\n                fake_factory = self.connection_factory_factory()\n                fetch = live_fetch(url, self.policy, journal.hook, connection_factory=fake_factory)', 1)
p.write_text(t, encoding="ascii", errors="backslashreplace")
compile(t, str(p), "exec")
print("wired", len(t))
