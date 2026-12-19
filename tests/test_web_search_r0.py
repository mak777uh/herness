"""T-429 offline unittest matrix: stub transport, injected sockets, typed denials.

Run: <real-python> -B -m unittest tests.test_web_search_r0 -v (stdlib only; no live network).
All journal writes use a fresh temporary directory per test under TEMP.
"""
from __future__ import annotations

import json
import socket
import subprocess
import sys
import tempfile
import unittest
import unittest.mock as mock
from dataclasses import dataclass
from pathlib import Path

from tests import _web_r0_imports as r0
from tests._web_r0_imports import ws

R = ws.Refusal
ROOT = Path(__file__).resolve().parents[1]
HTTPS = "https://example.test/doc"
BING = "https://www.bing.com/search?q=herness&format=rss"
DUCK = "https://html.duckduckgo.com/html/?q=herness"
GOOD_IP = "2606:4700:4700::6810:0001"
GOOD_BING_IP = "2606:4700:4700::6810:1"


def page(body="Hello plain world.", status=200, content_type="text/html; charset=utf-8", **kw):
    return {"body": body, "status": status, "content_type": content_type, **kw}


def rss(items=('<item><title>&lt;script&gt;boom&lt;/script&gt;RSS</title><link>https://example.test/not-fetched</link>'
               '<description>&lt;b&gt;note&lt;/b&gt; &amp; more</description></item>',)):
    return ('<?xml version="1.0"?><rss><channel>' + "".join(items) + '</channel></rss>').encode()


class FakeSocket:
    def __init__(self, peer):
        self.peer = peer
    def getpeername(self):
        return (self.peer, 443)
    def close(self):
        pass


@dataclass
class FakeResponse:
    status: int
    body: bytes
    headers: dict
    read_calls: list | None = None

    def getheader(self, name, default=None):
        return self.headers.get(name, default)

    def read(self, count=-1):
        if self.read_calls is not None:
            self.read_calls.append(count)
        if count < 0:
            raise AssertionError("unbounded read is forbidden")
        return self.body[:count]


class FakeConnection:
    """Offline fake: the wrapper explicitly marks it so no OS socket is used."""
    def __init__(self, reply=None, *, peer=GOOD_IP, error=None, redirect=None):
        self.reply, self.peer, self.error, self.redirect = reply, peer, error, redirect
        self.requests = []
        self.sock = None
        self._r0_fake = True

    def request(self, method, path, body=None, headers=None):
        self.requests.append((method, path, body, headers))

    def getresponse(self):
        if self.error:
            raise self.error
        if self.redirect:
            return FakeResponse(302, b"", {"Location": self.redirect})
        return self.reply

    def close(self):
        self.sock = None


class R0Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="t429-r0-")
        self.root = Path(self.tmp.name)
        self.n = 0

    def tearDown(self):
        self.tmp.cleanup()

    def policy(self, **kw):
        if "allowlist" not in kw:
            kw["allowlist"] = (*ws.DEFAULT_ALLOWLIST, "example.test")
        return ws.Policy.build(**kw)

    def fake_factory(self):
        reply = FakeResponse(200, rss(), {"Content-Type": "application/rss+xml"})
        return lambda target, timeout, context: FakeConnection(reply)

    def broker(self, fixtures=None, live=False, **kw):
        fake = live and fixtures is None
        return ws.Broker(self.policy(**kw), transport=ws.StubTransport(fixtures) if not fake else ws.live_fetch,
                         live=live,
                         connection_factory_factory=(self.fake_factory if fake else None),
                         policy_check=self.offline_check)

    def offline_check(self, url):
        """Fake scope policy without any resolver/socket; all scope is exercised by live adapter checks."""
        host = ws.urllib.parse.urlsplit(url).hostname or ""
        if host not in ("example.test", "www.bing.com", "html.duckduckgo.com", "allowed.test"):
            raise ws.net_policy.Refused("private", "offline route not allowed")
        return [GOOD_BING_IP if host == "www.bing.com" else GOOD_IP if ":" in ws._stub_dns(url)[0] else ws._stub_dns(url)[0]]

    def journal(self):
        self.n += 1
        j = ws.ScopedJournal(self.root, f"run{self.n}", f"cell{self.n}")
        j.begin()
        return j

    def refuse(self, code, fn, *args, **kw):
        with self.assertRaises(R) as cm:
            fn(*args, **kw)
        self.assertEqual(code, cm.exception.code)
        return cm.exception


class SearchAndExtractionTests(R0Base):
    def test_stub_search_allowlist_and_provenance(self):
        result = ws.process(ws.Request(self.root, "run1", "cell1", "stub", "search", "herness"))
        self.assertEqual(2, len(result["results"]))
        self.assertFalse(result["live"])
        self.assertEqual(1, result["dropped_untrusted_results"])
        self.assertEqual("https://example.test/reference?view=1&lang=en", result["results"][0]["url"])
        p = result["provenance"][0]
        self.assertEqual(DUCK, p["url"])
        self.assertRegex(p["sha256"], r"^[0-9a-f]{64}$")
        self.assertTrue(p["fetched_at"].endswith("Z"))
        self.assertEqual("40.114.177.156", p["peer_ip"])
        self.assertNotIn("blocked.test", str(result["results"]))
        self.assertEqual("Reference & Notes", result["results"][0]["title"])
        self.assertIn("Deterministic reference notes", result["results"][0]["snippet"])
        j = ws.ScopedJournal(self.root, "run1", "cell1")
        saved = j.path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(3, len(saved))
        self.assertTrue(all('"run_id": "run1"' in line for line in saved))

    def test_stub_open_strips_scripts_markup_and_links(self):
        result = ws.process(ws.Request(self.root, "run1", "cell1", "stub", "open", ws.STUB_OPEN_URL))
        j = ws.ScopedJournal(self.root, "run1", "cell1")
        self.assertTrue(result["ok"])
        self.assertIn("Plain text extraction is deterministic & offline.", result["text"])
        self.assertNotIn("DO_NOT_EMIT", result["text"])
        self.assertNotIn("alert", result["text"])
        self.assertNotIn("display:none", result["text"])
        self.assertNotIn("<", result["text"])
        self.assertNotIn("pixel", result["text"])
        self.assertEqual(0, sum('"redirect"' in line for line in j.path.read_text(encoding="utf-8").splitlines()))

    def test_extract_entities_not_reexecuted_as_html_and_whitespace(self):
        raw = b'<p>first &lt;script&gt;alert(1)&lt;/script&gt; &amp; text</p><!-- comment <tag> --><script>bad()</script><p>last</p>'
        text, cut = ws.extract_text(raw, "text/html", 1000)
        self.assertEqual("first ‹script›alert(1)‹/script› & text last", text)
        self.assertFalse(cut)

    def test_text_character_limit_is_explicit(self):
        text, cut = ws.extract_text(b"abcdef", "text/plain", 4)
        self.assertEqual("abcd", text)
        self.assertTrue(cut)

    def test_bing_rss_strips_markup_and_does_not_follow_links(self):
        b = self.broker({BING: page(rss(), content_type="application/rss+xml")})
        result = b.search("herness", engine="bing-rss", journal=self.journal())
        self.assertEqual(1, len(result["results"]))
        self.assertEqual("‹script›boom‹/script›RSS", result["results"][0]["title"])
        self.assertEqual("note & more", result["results"][0]["snippet"])
        self.assertEqual([BING], b.transport.requests)
        self.assertEqual(1, len(result["provenance"]))
        self.assertNotIn("</script>", result["text"].lower())
        self.assertNotIn("</script>", result["results"][0]["title"].lower())

    def test_rss_dtd_refused_and_html_rejected(self):
        for raw in (b'<!DOCTYPE x [<!ENTITY e "boomer">]><rss/>', b'<html>not XML</html>', b'<rss><broken>'):
            with self.subTest(prefix=raw[:16]):
                self.refuse("parse-error", ws.parse_search, raw, ws.STUB_SEARCH_URL, "bing-rss")

    def test_ddg_challenge_is_refusal_not_empty_success(self):
        self.refuse("no-results", ws.parse_search, b'<html>anomaly bots use DuckDuckGo</html>', ws.STUB_SEARCH_URL, "ddg-html")

    def test_ddg_proxy_redirect_decoded_as_data(self):
        raw = ('<a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.test%2Fa%3Fb%3D1">Title</a>'
               '<td class="result__snippet">Snip &amp; text</td>').encode()
        entry = ws.parse_search(raw, "https://html.duckduckgo.com/html/?q=x", "ddg-html")[0]
        self.assertEqual("https://example.test/a?b=1", entry["url"])
        self.assertEqual("Snip & text", entry["snippet"])

    def test_bad_query_and_engine_are_typed(self):
        b = self.broker()
        for query in (" ", "", "x" * 513, "a\x00b"):
            with self.subTest(query=query[:6]):
                self.refuse("bad-input", b.search, query, engine="ddg-html", journal=self.journal())
        self.refuse("bad-input", b.search, "ok", engine="google", journal=self.journal())

    def test_https_result_gate_and_dropped_count(self):
        body = '<a class="result__a" href="http://example.test/no">No</a><a class="result__a" href="https://example.test/ok">Ok</a>'
        r = self.broker({DUCK: page(body)}).search("herness", engine="ddg-html", journal=self.journal())
        self.assertEqual(["https://example.test/ok"], [i["url"] for i in r["results"]])
        self.assertEqual(1, r["dropped_untrusted_results"])

    def test_all_results_disallowed_is_not_success(self):
        self.refuse("not-allowed", self.broker({DUCK: page('<a class="result__a" href="http://example.test/no">No</a>')}).search,
                    "herness", engine="ddg-html", journal=self.journal())

    def test_non_text_and_unsupported_charset(self):
        self.refuse("unsupported-content", ws.extract_text, b"%PDF", "application/pdf", 100)
        text, cut = ws.extract_text(b"caf\xe9", "text/plain", 50, "no-such-codec")
        self.assertEqual("caf\ufffd", text)
        self.assertFalse(cut)


class NegativeControlTests(R0Base):
    def test_n01_allowlist_refusal_precedes_transport_and_bytes(self):
        b = self.broker()
        self.refuse("not-allowed", b.open_url, "https://evil.test/private", journal=self.journal())
        self.assertEqual([], b.transport.requests)

    def test_n01b_credentials_ports_lookalike_and_literals(self):
        for bad in ("https://user:pass@example.test/", "https://example.test.evil.test/", "https://example.test:8443/",
                    "https://example.test./", "https://example.test\\@evil.test/", "file:///etc/hosts",
                    "http://127.0.0.1/", "http://[::1]/", "gopher://example.test/"):
            with self.subTest(bad=bad):
                self.refuse("not-allowed", ws.check_url, bad, self.policy())
        self.assertEqual("https://1.1.1.1/x", ws.check_url("https://1.1.1.1/x", self.policy(allowlist=("1.1.1.1",))))

    def test_n02_redirect_denied_no_target_request(self):
        b = self.broker({HTTPS: page("", status=302, location="https://evil.test/x"), "https://evil.test/x": page("NO")})
        e = self.refuse("not-allowed", b.open_url, HTTPS + "?same=true", journal=self.journal())
        self.assertEqual("redirect", e.stage)
        self.assertEqual([HTTPS + "?same=true"], b.transport.requests)

    def test_n02b_protocol_relative_and_relative_redirect_requires_same_origin(self):
        for location, reason in (("//evil.test/x", "not-allowed"), ("/same-host-path", "unreachable"),
                                  ("https://evil.test/", "not-allowed")):
            with self.subTest(location=location):
                b = self.broker({HTTPS: page("", status=302, location=location)})
                self.refuse(reason, b.open_url, HTTPS, journal=self.journal())
                expected = [HTTPS, "https://example.test/same-host-path"] if reason == "unreachable" else [HTTPS]
                self.assertEqual(expected, b.transport.requests)

    def test_n02c_too_many_redirects_bounded(self):
        b = self.broker({"https://example.test/": page("", status=302, location="/1"),
                         "https://example.test/1": page("", status=302, location="/1")})
        self.refuse("too-many-redirects", b.open_url, "https://example.test/", journal=self.journal())
        self.assertEqual(2, len(b.transport.requests))

    def test_n02d_live_redirect_rechecks_before_second_dns_or_connect(self):
        url = "https://www.bing.com/search?q=example&format=rss"
        facts = []
        def dns(url):
            facts.append(("dns", url))
            return [GOOD_BING_IP]
        with mock.patch.object(ws.net_security, "_default_connection", side_effect=lambda t, *_: facts.append(("connect", t.url)) or FakeConnection(redirect="https://evil.test/x")), \
             mock.patch.object(ws.net_policy, "check_url", side_effect=dns):
            self.refuse("not-allowed", ws.live_fetch, url, self.policy(), self.journal().hook, policy_check=dns)
        self.assertEqual([("dns", url), ("connect", url)], facts)

    def test_n02e_live_same_host_redirect_gets_pinned_and_peer_checked(self):
        start, nxt = "https://example.test/start", "https://example.test/next"
        calls = []
        def factory(t, *args):
            calls.append(t.url)
            if t.url == start:
                return FakeConnection(redirect=nxt)
            c = FakeConnection(FakeResponse(200, b"Final text", {"Content-Type": "text/plain; charset=utf-8"}))
            c.sock = FakeSocket(GOOD_IP)
            return c
        f = ws.live_fetch(start, self.policy(allowlist=("example.test",)), self.journal().hook,
                          connection_factory=factory, policy_check=lambda _: [GOOD_IP])
        self.assertEqual([start, nxt], calls)
        self.assertEqual(b"Final text", f.body)
        self.assertEqual(str(ws.ipaddress.ip_address(GOOD_IP)), f.peer_ip)

    def test_n03_stub_and_actual_adapter_peer_mismatch(self):
        b = self.broker({HTTPS: page("MUST_NOT_RETURN", connect_to="203.0.113.99")})
        e = self.refuse("peer-mismatch", b.open_url, HTTPS, journal=self.journal())
        self.assertEqual("peer", e.stage)
        start = "https://www.bing.com/search?q=example&format=rss"
        target = ws.net_security.PinnedTarget(start, "https", "www.bing.com", 443, "www.bing.com", "www.bing.com", (GOOD_BING_IP,), GOOD_BING_IP)
        with mock.patch.object(ws.socket, "create_connection", return_value=FakeSocket("203.0.113.9")):
            with self.assertRaises(ws.net_security.NetSecurityError) as cm:
                ws.net_security.PinnedHTTPConnection(target, 1).connect()
            self.assertEqual("peer-mismatch", cm.exception.code)

    def test_n04_connect_and_read_timeout_live_adapter(self):
        url = "https://www.bing.com/search?q=example&format=rss"
        with self.subTest(mode="connect"):
            with mock.patch.object(ws.socket, "create_connection", side_effect=TimeoutError()):
                def factory(t, timeout, context):
                    c = ws.net_security.PinnedHTTPConnection(t, timeout)
                    c.connect()
                    return c
                e = self.refuse("timeout", ws.live_fetch, url, self.policy(), self.journal().hook,
                                connection_factory=factory, policy_check=lambda _: [GOOD_BING_IP])
                self.assertEqual("connect", e.stage)
        with self.subTest(mode="read"):
            e = self.refuse("timeout", ws.live_fetch, url, self.policy(), self.journal().hook,
                            connection_factory=lambda *_: FakeConnection(error=socket.timeout()),
                            policy_check=lambda _: [GOOD_BING_IP])
            self.assertEqual("read", e.stage)

    def test_n04b_stub_timeouts_unreachable_http(self):
        self.refuse("timeout", self.broker({HTTPS: {"error": "timeout"}}).open_url, HTTPS, journal=self.journal())
        self.refuse("unreachable", self.broker({}).open_url, HTTPS, journal=self.journal())
        self.refuse("http-error", self.broker({HTTPS: page("blocked", status=503)}).open_url, HTTPS, journal=self.journal())

    def test_n05_oversize_declared_and_bounded_read(self):
        self.refuse("oversize", self.broker({HTTPS: page("x" * 13)}, max_bytes=12).open_url, HTTPS, journal=self.journal())
        reads = []
        def factory(*_):
            c = FakeConnection(); c.sock = FakeSocket(GOOD_BING_IP)
            c.reply = FakeResponse(200, b"y" * 128, {"Content-Type": "text/plain"}, reads)
            return c
        self.refuse("oversize", ws.live_fetch, "https://www.bing.com/search?q=example&format=rss",
                    self.policy(max_bytes=12), self.journal().hook, connection_factory=factory,
                    policy_check=lambda _: [GOOD_BING_IP])
        self.assertEqual([13], reads)

    def test_n05b_unbounded_or_invalid_policy_refused(self):
        for kw in ({"max_bytes": ws.net_security.MAX_FETCH_BYTES + 1}, {"timeout": True}, {"timeout": 0.0},
                   {"max_bytes": 0}, {"max_chars": 1_000_000}, {"max_redirects": 6}):
            with self.subTest(kw=kw):
                self.refuse("bad-input", ws.Policy.build, **kw)
        self.refuse("not-allowed", ws.Policy.build, allowlist=())
        self.refuse("bad-input", ws.Policy.build, allowlist=("*.example.test",))

    def test_n06_namespace_required_and_reuse(self):
        self.refuse("namespace-required", ws.ScopedJournal, self.root, None, "cell")
        self.refuse("namespace-required", ws.ScopedJournal, self.root, "../x", "cell")
        j = self.journal()
        r = ws.Request(self.root, j.run_id, j.cell_id, "stub", "open", ws.STUB_OPEN_URL)
        self.refuse("state-error", ws.process, r)
        self.refuse("state-error", j.begin)
        self.assertFalse((self.root / "web-search-r0" / j.run_id / j.cell_id / "session.json").exists())

    def test_n06b_live_cannot_switch_to_stub_or_back(self):
        b = ws.Broker(self.policy(), transport=ws.live_fetch, live=True, policy_check=self.offline_check)
        self.refuse("state-error", b.open_url, HTTPS, journal=self.journal(), transport=ws.StubTransport({}))
        b = self.broker()
        self.refuse("state-error", b.open_url, "https://www.bing.com/search?q=example&format=rss", journal=self.journal(), transport=ws.live_fetch)

    def test_n07_redirect_without_location_is_typed(self):
        e = self.refuse("bad-input", self.broker({HTTPS: page("", status=302)}).open_url, HTTPS, journal=self.journal())
        self.assertEqual("redirect", e.stage)

    def test_n07b_traversal_and_dot_names_blocked_before_write(self):
        state = self.root / "isolated"
        for run in ("..", "a/b", "a\\b", "", ".", "bad\x00"):
            with self.subTest(run=run):
                self.refuse("namespace-required", ws.ScopedJournal, state, run, "cell")
        self.assertFalse(state.exists())

    def test_n08_auto_fallback_only_on_provider_availability(self):
        fallback = ws.StubTransport({DUCK: page(ws._STUB_SEARCH_PAGE)})
        fallback._r0_fake_transport = True
        b = ws.Broker(self.policy(), transport=fallback, live=True,
                      connection_factory_factory=lambda: lambda *_: FakeConnection(error=ConnectionRefusedError()),
                      policy_check=self.offline_check)
        r = b.search("herness", engine="auto", journal=self.journal())
        self.assertEqual("ddg-html", r["engine"])
        self.assertEqual("unreachable", r["auto_attempts"][0]["code"])
        with self.subTest("redirect refusal is not masked by provider fallback"):
            # check at the real adapter before any DNS: only the first host can be reached.
            calls = []
            def factory(*_):
                calls.append(1)
                c = FakeConnection(redirect="https://evil.test/"); c._r0_fake = True; return c
            with mock.patch.object(ws.net_security, "_default_connection", side_effect=factory):
                e = self.refuse("not-allowed", ws.live_fetch, BING, self.policy(), self.journal().hook,
                                policy_check=lambda _: [GOOD_BING_IP])
            self.assertEqual("redirect", e.stage)
            self.assertEqual([1], calls)


class JournalAndSafetyTests(R0Base):
    def test_refusal_does_not_return_body_or_raw_html(self):
        b = self.broker({HTTPS: {"error": "timeout", "body": b"SECRET_BODY"}})
        e = self.refuse("timeout", b.open_url, HTTPS, journal=self.journal())
        self.assertNotIn("SECRET_BODY", str(ws.failed_response(e)))
        self.assertEqual(set(ws.failed_response(e)["error"]), {"code", "message", "stage"})

    def test_journal_holds_bound_peer_and_exposes_no_body(self):
        j = self.journal()
        self.broker({HTTPS: page("NEVER_LOGGED_BODY")}).open_url(HTTPS, journal=j)
        raw = j.path.read_text(encoding="utf-8")
        self.assertNotIn("NEVER_LOGGED_BODY", raw)
        self.assertIn("request:" + ws.check_url(HTTPS, self.policy()), raw)
        self.assertIn('"event": "done"', raw)

    def test_same_host_allowlist_is_exact(self):
        b = self.broker({HTTPS: page("ok")}, allowlist=("example.test",))
        self.assertEqual("ok", b.open_url(HTTPS, journal=self.journal())["text"])
        self.refuse("not-allowed", b.open_url, "https://www.example.test/", journal=self.journal())

    def test_negative_raw_control_characters(self):
        self.refuse("bad-input", ws.check_url, "https://example.test/a%ZZ", self.policy())
        self.refuse("bad-input", ws.check_url, "https://example.test/\n", self.policy())

    def test_cli_without_secret_reads_stub_and_refusal_rc(self):
        cli = ROOT / "bin" / "wsr0_search.py"
        argv = [sys.executable, "-B", str(cli), "search", "example", "--mode", "stub", "--run-id", "cli1",
                "--cell-id", "cell1", "--state-root", str(self.root)]
        hello = subprocess.run(argv, text=True, capture_output=True, encoding="utf-8", check=False)
        self.assertEqual(0, hello.returncode, hello.stderr)
        obj = json.loads(hello.stdout)
        self.assertEqual(2, len(obj["results"]))
        again = subprocess.run(argv, text=True, capture_output=True, encoding="utf-8", check=False)
        self.assertEqual(1, again.returncode, again.stderr)
        self.assertEqual("state-error", json.loads(again.stdout)["error"]["code"])
        bad = subprocess.run([sys.executable, "-B", str(cli), "open", "--url", "https://blocked.test/", "--mode", "stub",
                              "--run-id", "cli2", "--cell-id", "cell2", "--state-root", str(self.root)],
                             text=True, capture_output=True, encoding="utf-8", check=False)
        self.assertEqual(1, bad.returncode, bad.stderr)
        self.assertEqual("not-allowed", json.loads(bad.stdout)["error"]["code"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
