"""T-140: loopback HTTP sidecar for herness-gas-bridge P1.

Only `/manifest`, `/health`, `/node_pub`, `/surface/json`, `POST /tasks`.
No `/auth`, no `/deed` signing oracle, no `/run`; no access logs/bodies/secrets.
The server binds loopback only and never talks to GAS/GOS or the external network.
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

from .bridge import BridgeError, GasBridge, MAX_BODY

LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


class BridgeHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, bridge: GasBridge):
        self.bridge = bridge
        super().__init__(address, _make_handler(bridge))


def create_bridge_server(bridge: GasBridge, host: str = "127.0.0.1", port: int = 0) -> BridgeHTTPServer:
    if host not in LOOPBACK_HOSTS:
        raise BridgeError("bridge P1: только loopback host (127.0.0.1/localhost/::1)", "BAD_HOST", 500)
    if not isinstance(port, int) or isinstance(port, bool) or not (0 <= port <= 65535):
        raise BridgeError("bridge P1: неверный port", "BAD_PORT", 500)
    return BridgeHTTPServer((host, port), bridge)


def _make_handler(bridge: GasBridge):
    class Handler(BaseHTTPRequestHandler):
        server_version = "herness-gas-bridge"
        sys_version = ""

        def log_message(self, fmt, *args):  # no access logs (no bodies/prompts/secrets)
            return

        def _send(self, status: int, payload: dict) -> None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _error(self, error: BridgeError) -> None:
            self._send(error.status, {"error": error.code, "read_only": True})

        def _body(self):
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError as error:
                raise BridgeError("Content-Length не число", "BAD_REQUEST", 400) from error
            if length < 0:
                raise BridgeError("Content-Length отрицательный", "BAD_REQUEST", 400)
            if length > MAX_BODY:
                raise BridgeError("тело запроса слишком большое", "PAYLOAD_TOO_LARGE", 413)
            raw = self.rfile.read(length)
            if not raw:
                raise BridgeError("пустое тело запроса", "BAD_REQUEST", 400)
            try:
                return json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError) as error:
                raise BridgeError("тело не JSON", "BAD_REQUEST", 400) from error

        def do_GET(self):  # noqa: N802
            path = unquote(urlsplit(self.path).path)
            try:
                if path == "/manifest":
                    self._send(200, bridge.manifest())
                    return
                if path == "/health":
                    self._send(200, bridge.health())
                    return
                if path == "/node_pub":
                    self._send(200, bridge.node_pub_document())
                    return
                if path == "/surface/json":
                    self._send(200, bridge.surface())
                    return
                if path in ("/auth", "/deed", "/deed/verify", "/run", "/v1/bridges/open"):
                    raise BridgeError("not supported (no /auth, /deed, /run; owner-signed capability only)", "NOT_FOUND", 404)
                raise BridgeError("not found", "NOT_FOUND", 404)
            except BridgeError as error:
                self._error(error)
            except Exception:  # noqa: BLE001 — no body/secrets in response
                self._send(500, {"error": "INTERNAL", "read_only": True})

        def do_POST(self):  # noqa: N802
            path = unquote(urlsplit(self.path).path)
            try:
                if path == "/tasks":
                    body = self._body()
                    result = bridge.execute(body)
                    self._send(200, result)
                    return
                if path in ("/auth", "/deed", "/deed/verify", "/run", "/v1/bridges/open"):
                    raise BridgeError("not supported (no /auth, /deed signing oracle, /run)", "NOT_FOUND", 404)
                if path == "/manifest" or path == "/health":
                    raise BridgeError("метод не поддерживается", "METHOD_NOT_ALLOWED", 405)
                raise BridgeError("not found", "NOT_FOUND", 404)
            except BridgeError as error:
                self._error(error)
            except Exception:  # noqa: BLE001
                self._send(500, {"error": "INTERNAL", "read_only": True})

    return Handler
