"""Security tests for the CDP endpoint's local-only network boundary."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import cdp_perception as cdp


def addrinfo(address: str, port: int = 9222):
    family = cdp.socket.AF_INET6 if ":" in address else cdp.socket.AF_INET
    sockaddr = (address, port, 0, 0) if family == cdp.socket.AF_INET6 else (address, port)
    return (family, cdp.socket.SOCK_STREAM, cdp.socket.IPPROTO_TCP, "", sockaddr)


class FakeSocket:
    def __init__(self):
        self.sent = []
        self.timeout = None

    def sendall(self, value):
        self.sent.append(value)

    def recv(self, _size):
        return b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\n\r\n"

    def settimeout(self, value):
        self.timeout = value


class LoopbackValidationTests(unittest.TestCase):
    def test_accepts_numeric_loopback_addresses(self):
        self.assertEqual(cdp._resolve_loopback_host("127.0.0.1", 9222), "127.0.0.1")
        self.assertEqual(cdp._resolve_loopback_host("::1", 9222), "::1")
        self.assertEqual(cdp._resolve_loopback_host("[::1]", 9222), "::1")

    def test_localhost_is_resolved_and_pinned_to_numeric_loopback(self):
        with mock.patch.object(cdp.socket, "getaddrinfo", return_value=[
            addrinfo("127.0.0.1"), addrinfo("::1")
        ]) as resolve:
            result = cdp._resolve_loopback_host("localhost", 9222)
        self.assertEqual(result, "127.0.0.1")
        resolve.assert_called_once()

    def test_localhost_dns_rebinding_to_remote_address_is_rejected(self):
        with mock.patch.object(cdp.socket, "getaddrinfo", return_value=[addrinfo("192.0.2.10")]):
            with self.assertRaises(cdp.CdpError) as caught:
                cdp._resolve_loopback_host("localhost", 9222)
        self.assertEqual(caught.exception.code, "CDP_NON_LOOPBACK_HOST")

    def test_rejects_remote_or_wildcard_hosts_without_resolution(self):
        for host in ("example.com", "192.0.2.10", "0.0.0.0", "8.8.8.8"):
            with self.subTest(host=host):
                with mock.patch.object(cdp.socket, "getaddrinfo") as resolve:
                    with self.assertRaises(cdp.CdpError) as caught:
                        cdp._resolve_loopback_host(host, 9222)
                self.assertEqual(caught.exception.code, "CDP_NON_LOOPBACK_HOST")
                resolve.assert_not_called()

    def test_http_endpoint_rejects_remote_host_before_open(self):
        with mock.patch.object(cdp.urllib.request, "build_opener") as build_opener:
            with self.assertRaises(cdp.CdpError) as caught:
                cdp.list_targets("example.com", 9222)
        self.assertEqual(caught.exception.code, "CDP_NON_LOOPBACK_HOST")
        build_opener.assert_not_called()

    def test_http_discovery_disables_environment_proxies(self):
        class FakeResponse:
            def __init__(self, body):
                self.body = body
            def __enter__(self):
                return self
            def __exit__(self, *_args):
                return False
            def read(self):
                return self.body

        proxy_handler = object()
        fake_opener = mock.Mock()
        fake_opener.open.side_effect = [FakeResponse(b"[]"), FakeResponse(b"{}")]
        with mock.patch.object(cdp.urllib.request, "ProxyHandler", return_value=proxy_handler) as make_proxy, \
             mock.patch.object(cdp.urllib.request, "build_opener", return_value=fake_opener) as build:
            self.assertEqual(cdp.list_targets("127.0.0.1", 9222), [])
            self.assertEqual(cdp.list_versions("127.0.0.1", 9222), {})
        self.assertEqual(make_proxy.call_count, 2)
        make_proxy.assert_has_calls([mock.call({}), mock.call({})])
        self.assertEqual(build.call_count, 2)
        build.assert_has_calls([
            mock.call(proxy_handler, cdp._NoRedirect),
            mock.call(proxy_handler, cdp._NoRedirect),
        ])
        self.assertEqual(fake_opener.open.call_count, 2)

    def test_websocket_connects_to_pinned_numeric_ip(self):
        fake = FakeSocket()
        with mock.patch.object(cdp.socket, "getaddrinfo", return_value=[addrinfo("127.0.0.1")]), \
             mock.patch.object(cdp.socket, "create_connection", return_value=fake) as connect:
            returned = cdp._ws_connect("ws://localhost:9222/devtools/page/1")
        self.assertIs(returned, fake)
        connect.assert_called_once_with(("127.0.0.1", 9222), timeout=5.0)
        request = fake.sent[0].decode("ascii")
        self.assertIn("Host: localhost:9222", request)

    def test_websocket_rejects_remote_host_credentials_and_bad_scheme(self):
        with mock.patch.object(cdp.socket, "create_connection") as connect:
            with self.assertRaises(cdp.CdpError) as caught:
                cdp._ws_connect("ws://example.com:9222/devtools/page/1")
            self.assertEqual(caught.exception.code, "CDP_NON_LOOPBACK_HOST")
            for url in (
                "ftp://127.0.0.1:9222/devtools/page/1",
                "ws://user:pass@127.0.0.1:9222/devtools/page/1",
            ):
                with self.subTest(url=url):
                    with self.assertRaises(cdp.CdpError) as caught:
                        cdp._ws_connect(url)
                    self.assertEqual(caught.exception.code, "CDP_BAD_URL")
        connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
