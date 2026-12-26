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


class LoopbackValidationTests(unittest.TestCase):
    def test_accepts_localhost_and_loopback_addresses(self):
        for host in ("localhost", "localhost.", "127.0.0.1", "::1", "[::1]"):
            with self.subTest(host=host):
                cdp._require_loopback_host(host)

    def test_rejects_remote_or_wildcard_hosts(self):
        for host in ("example.com", "192.0.2.10", "0.0.0.0", "8.8.8.8"):
            with self.subTest(host=host):
                with self.assertRaises(cdp.CdpError) as caught:
                    cdp._require_loopback_host(host)
                self.assertEqual(caught.exception.code, "CDP_NON_LOOPBACK_HOST")

    def test_http_endpoint_rejects_remote_host_before_open(self):
        with mock.patch.object(cdp.urllib.request, "build_opener") as build_opener:
            with self.assertRaises(cdp.CdpError) as caught:
                cdp.list_targets("example.com", 9222)
        self.assertEqual(caught.exception.code, "CDP_NON_LOOPBACK_HOST")
        build_opener.assert_not_called()

    def test_websocket_rejects_remote_host_before_connect(self):
        with mock.patch.object(cdp.socket, "create_connection") as connect:
            with self.assertRaises(cdp.CdpError) as caught:
                cdp._ws_connect("ws://example.com:9222/devtools/page/1")
        self.assertEqual(caught.exception.code, "CDP_NON_LOOPBACK_HOST")
        connect.assert_not_called()

    def test_websocket_rejects_credentials_and_bad_scheme(self):
        for url in (
            "ftp://127.0.0.1:9222/devtools/page/1",
            "ws://user:pass@127.0.0.1:9222/devtools/page/1",
        ):
            with self.subTest(url=url):
                with self.assertRaises(cdp.CdpError) as caught:
                    cdp._ws_connect(url)
                self.assertEqual(caught.exception.code, "CDP_BAD_URL")


if __name__ == "__main__":
    unittest.main()
