"""Тесты моста: ключ не утекает, токен проверяется, журнал без тел и заголовков."""

from __future__ import annotations

import http.client
import json
import socket
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bin import bridge as bridge_mod  # noqa: E402

CASES: list[tuple[str, callable]] = []


def case(name: str):
    def wrap(fn):
        CASES.append((name, fn))
        return fn
    return wrap


class FakeUpstream(BaseHTTPRequestHandler):
    received: list[dict] = []
    sessions: list[str] = []

    def log_message(self, *args):
        return

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length)
        FakeUpstream.received.append({
            "auth": self.headers.get("Authorization", ""),
            "body": body.decode("utf-8", "replace"),
        })
        FakeUpstream.sessions.append(self.headers.get("x-opencode-session", ""))
        payload = b'{"choices":[{"message":{"content":"ok"}}]}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def start(handler_cls):
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, server.server_address[1]


def with_bridge(upstream_url: str, log_path: Path):
    token = "local-" + "tk-123"
    b = bridge_mod.Bridge(
        upstream_url,
        "PROVIDER-KEY-SECRET",
        token,
        log_path,
        allow_loopback_http=True,
    )
    server = ThreadingHTTPServer(("127.0.0.1", 0), bridge_mod.make_handler(b))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server.server_address[1], token


def exchange(port: int, method: str, path: str, headers: list[tuple[str, str]],
            body: bytes = b"") -> tuple[int, bytes]:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        connection.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
        for name, value in headers:
            connection.putheader(name, value)
        connection.endheaders(body)
        try:
            if connection.sock is not None:
                connection.sock.shutdown(socket.SHUT_WR)
        except OSError:
            # Сервер может уже закрыть соединение (Connection: close) до нашего FIN.
            # Это не ошибка запроса: ответ всё равно читаем через getresponse().
            pass
        response = connection.getresponse()
        return int(response.status), response.read()
    finally:
        connection.close()


def post(port: int, path: str, token: str | None, body: bytes) -> tuple[int, bytes]:
    headers = [("Host", f"127.0.0.1:{port}")]
    if token:
        headers.append(("Authorization", f"Bearer {token}"))
    headers.extend([
        ("Content-Type", "application/json"),
        ("Content-Length", str(len(body))),
        ("Connection", "close"),
    ])
    return exchange(port, "POST", path, headers, body)


@case("без локального токена — 401, провайдер не тронут")
def _():
    with tempfile.TemporaryDirectory() as tmp:
        upstream, up_port = start(FakeUpstream)
        port, _token = with_bridge(f"http://127.0.0.1:{up_port}/v1/x", Path(tmp) / "log.jsonl")
        FakeUpstream.received = []
        status, _ = post(port, "/v1/chat/completions", None, b'{"model":"m"}')
        assert status == 401, status
        assert FakeUpstream.received == []
        upstream.shutdown()


@case("с токеном — 200, провайдер получает настоящий ключ, а не локальный")
def _():
    with tempfile.TemporaryDirectory() as tmp:
        upstream, up_port = start(FakeUpstream)
        port, token = with_bridge(f"http://127.0.0.1:{up_port}/v1/x", Path(tmp) / "log.jsonl")
        FakeUpstream.received = []
        status, body = post(port, "/v1/chat/completions", token, '{"model":"m"}'.encode())
        assert status == 200, status
        assert b"ok" in body
        sent = FakeUpstream.received[0]
        assert sent["auth"] == "Bearer PROVIDER-KEY-SECRET", sent["auth"]
        assert token not in sent["auth"]
        upstream.shutdown()


@case("путь вне /v1 — 404 и никакой пересылки")
def _():
    with tempfile.TemporaryDirectory() as tmp:
        upstream, up_port = start(FakeUpstream)
        port, token = with_bridge(f"http://127.0.0.1:{up_port}/v1/x", Path(tmp) / "log.jsonl")
        FakeUpstream.received = []
        status, _ = post(port, "/admin/secret", token, b"{}")
        assert status == 404, status
        assert FakeUpstream.received == []
        upstream.shutdown()


@case("журнал не содержит ни тела, ни ключа, ни токена")
def _():
    with tempfile.TemporaryDirectory() as tmp:
        log_path = Path(tmp) / "log.jsonl"
        upstream, up_port = start(FakeUpstream)
        port, token = with_bridge(f"http://127.0.0.1:{up_port}/v1/x", log_path)
        post(port, "/v1/chat/completions", token, '{"model":"m","secret":"ТЕЛО"}'.encode())
        time.sleep(0.2)
        text = log_path.read_text(encoding="utf-8")
        entry = json.loads(text.strip().splitlines()[-1])
        assert "ТЕЛО" not in text
        assert "PROVIDER-KEY-SECRET" not in text
        assert token not in text
        assert entry["status"] == 200 and entry["bytes_in"] > 0 and entry["bytes_out"] > 0
        upstream.shutdown()


@case("отпечаток токена в журнале есть, но не сам токен")
def _():
    assert bridge_mod.token_fingerprint("abc") == bridge_mod.token_fingerprint("abc")
    assert bridge_mod.token_fingerprint("abc") != bridge_mod.token_fingerprint("abd")
    assert "abc" not in bridge_mod.token_fingerprint("abc")


@case("сессия стабильна между запросами (иначе нет prompt-cache)")
def _():
    with tempfile.TemporaryDirectory() as tmp:
        upstream, up_port = start(FakeUpstream)
        port, token = with_bridge(f"http://127.0.0.1:{up_port}/v1/x", Path(tmp) / "log.jsonl")
        FakeUpstream.sessions = []
        post(port, "/v1/chat/completions", token, b'{"model":"m"}')
        post(port, "/v1/chat/completions", token, b'{"model":"m"}')
        assert len(FakeUpstream.sessions) == 2, FakeUpstream.sessions
        assert FakeUpstream.sessions[0] == FakeUpstream.sessions[1], FakeUpstream.sessions
        assert FakeUpstream.sessions[0], "сессия пустая"
        upstream.shutdown()


@case("без ключа провайдера мост не стартует")
def _():
    with tempfile.TemporaryDirectory() as tmp:
        token_file = Path(tmp) / "token.txt"
        token_file.write_text("t\n", encoding="utf-8")
        old = bridge_mod.os.environ.pop("HS_BRIDGE_KEY", None)
        try:
            code = bridge_mod.main([
                "--upstream", "https://example.test/v1/x", "--token-file", str(token_file)])
        finally:
            if old is not None:
                bridge_mod.os.environ["HS_BRIDGE_KEY"] = old
        assert code == 2, code


@case("не-https upstream отвергается")
def _():
    with tempfile.TemporaryDirectory() as tmp:
        token_file = Path(tmp) / "token.txt"
        token_file.write_text("t\n", encoding="utf-8")
        code = bridge_mod.main([
            "--upstream", "http://example.test/v1/x", "--token-file", str(token_file)])
        assert code == 2, code


@case("credentials и неоднозначный port в upstream отвергаются")
def _():
    for url in (
        "https://user:pass@example.test/v1/x",
        "https://example.test:bad/v1/x",
        "https://example.test:/v1/x",
        "https://example.test\\@evil.test/v1/x",
    ):
        allowed, why = bridge_mod.upstream_allowed(url)
        assert not allowed and why, (url, allowed, why)


@case("loopback HTTP требует явного test-only флага")
def _():
    url = "http://127.0.0.1:8790/v1/chat/completions"
    assert not bridge_mod.upstream_allowed(url)[0]
    assert bridge_mod.upstream_allowed(url, allow_loopback_http=True)[0]
    assert not bridge_mod.upstream_allowed("http://127.0.0.1.evil.test/v1/x", True)[0]


@case("origin allowlist сравнивает точные hostname и port")
def _():
    url = "https://example.test:444/v1/x"
    allowed, why = bridge_mod.upstream_allowed(
        url,
        allowed_origins=("https://example.test:443/v1/x",),
    )
    assert not allowed and "allowlist" in why, (allowed, why)
    assert bridge_mod.upstream_allowed(
        url,
        allowed_origins=("https://EXAMPLE.test:444/other",),
    )[0]


def main() -> int:
    failed = 0
    for name, fn in CASES:
        try:
            fn()
            ok = True
        except AssertionError:
            ok = False
        failed += 0 if ok else 1
        print(f"[{'ok' if ok else 'FAIL'}] {name}")
    print(f"\nмост: {len(CASES) - failed}/{len(CASES)} ok")
    print(f"провалов: {failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
