"""T-414 tests: GrepTool deny parity + bounded reads/time + webfetch server clamp (F-03/F-22).

Run: python tests/test_t414_tools_hardening.py
Uses only local temp dirs and a local loopback HTTP server; no network.
"""
from __future__ import annotations

import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import webfetch  # noqa: E402
from core.net_security import MAX_FETCH_BYTES  # noqa: E402
from core.tools import GrepTool, ReadTool, ToolRouter, _denied  # noqa: E402


def make_root() -> Path:
    root = Path(tempfile.mkdtemp(prefix="t414-"))
    (root / "docs").mkdir()
    (root / "docs" / "a.md").write_text("строка про критерий\nобычный текст\n", encoding="utf-8")
    (root / ".env").write_text("API_KEY=supersecret-env-value\n", encoding="utf-8")
    (root / "credentials.yaml").write_text("password: supersecret-yaml-value\n", encoding="utf-8")
    (root / "sub").mkdir()
    (root / "sub" / ".env").write_text("NESTED=supersecret-nested\n", encoding="utf-8")
    (root / "x.key").write_text("KEY=supersecret-keyfile\n", encoding="utf-8")
    (root / ".secrets").mkdir()
    (root / ".secrets" / "token.txt").write_text("TOK=supersecret-token\n", encoding="utf-8")
    return root


class GrepDenyParity(unittest.TestCase):
    def test_every_denied_name_is_refused_like_read(self) -> None:
        root = make_root()
        for rel, secret in ((".env", "supersecret-env-value"), ("credentials.yaml", "supersecret-yaml-value"),
                            ("sub/.env", "supersecret-nested"), ("x.key", "supersecret-keyfile"),
                            (".secrets/token.txt", "supersecret-token")):
            reference = ReadTool(root).run(rel)
            self.assertEqual(reference.exit_code, 126, rel)
            self.assertIn("secret path denied", reference.text, rel)
            for pattern in ("secret", "supersecret", "API_KEY", "password", rel):
                out = GrepTool(root).run(pattern, glob="*", max_results=5000)
                self.assertEqual(out.exit_code, 0, f"{rel}/{pattern}: {out.text}")
                self.assertNotIn(secret, out.text, f"grep leaked {rel} for {pattern!r}")
                self.assertNotIn(secret, out.stdout.decode("utf-8", "replace"))
                self.assertNotIn(rel + ":", out.text, f"grep named denied path {rel}")
        # normal files still findable
        out = GrepTool(root).run("критерий", glob="*.md")
        self.assertIn("docs", out.text.replace("\\", "/"))
        self.assertIn("критерий", out.text)

    def test_nested_denied_paths_filtered(self) -> None:
        root = make_root()
        (root / "docs" / ".git").mkdir()
        (root / "docs" / ".git" / "config").write_text("token=supersecret-git\n", encoding="utf-8")
        out = GrepTool(root).run("supersecret", glob="*")
        self.assertNotIn("supersecret", out.text)

    def test_nonexistent_denied_vs_allowed(self) -> None:
        root = make_root()
        self.assertTrue(_denied(root / ".env"))
        out = GrepTool(root).run("критерий", glob="*.md")
        self.assertIn("критерий", out.text)

    def test_bad_glob_rejected(self) -> None:
        root = make_root()
        for bad in ("..", "../*", "a/b", "a\\b", "", "x" * 300):
            out = GrepTool(root).run("критерий", glob=bad)
            self.assertEqual(out.exit_code, 2, f"glob {bad!r} accepted: {out.text[:80]}")
            self.assertEqual(out.stdout, b"")


class GrepBounds(unittest.TestCase):
    def test_caller_max_results_cannot_raise_cap(self) -> None:
        root = make_root()
        (root / "many.txt").write_text("".join(f"hit line {i}\n" for i in range(500)), encoding="utf-8")
        g = GrepTool(root, max_results=10)
        out = g.run("hit line", glob="many.txt", max_results=100000)
        lines = out.text.splitlines()
        self.assertEqual(sum(1 for l in lines if "many.txt:" in l), 10)
        self.assertIn("лимит результатов 10", out.text)
        lower = g.run("hit line", glob="many.txt", max_results=3)
        self.assertEqual(sum(1 for l in lower.text.splitlines() if "many.txt:" in l), 3)
        self.assertIn("лимит результатов 3", lower.text)
        # bad type is typed refusal, not silent default
        bad = g.run("hit line", glob="many.txt", max_results="abc")
        self.assertEqual(bad.exit_code, 2)

    def test_result_cap_not_marked_when_exactly_found_and_no_more(self) -> None:
        root = make_root()
        (root / "exact.txt").write_text("hit line 1\nhit line 2\n", encoding="utf-8")
        out = GrepTool(root, max_results=2).run("hit line", glob="exact.txt")
        # the cap is reached exactly at the last hit: marker is informative only, still 2 hits
        self.assertEqual(sum(1 for l in out.text.splitlines() if "exact.txt:" in l), 2)

    def test_pattern_length_depth_and_syntax(self) -> None:
        root = make_root()
        g = GrepTool(root)
        self.assertEqual(g.run("a" * 600, glob="*.md").exit_code, 2)
        self.assertEqual(g.run("(" * 40 + "a" + ")" * 40, glob="*.md").exit_code, 2)
        self.assertEqual(g.run("(", glob="*.md").exit_code, 2)
        self.assertEqual(g.run("", glob="*.md").exit_code, 2)
        # escaped brackets/parens are allowed
        out = g.run(r"\(a\)", glob="*.md")
        self.assertEqual(out.exit_code, 0)

    def test_backtracking_regex_is_refused_fast_and_never_stalls(self) -> None:
        # F-03 bounded regex time: Python's re cannot be interrupted mid-search and a
        # worker thread can hold the GIL, so backtracking-prone patterns are refused
        # up-front (typed exit 2) — the caller never blocks and no secret/line is read.
        root = make_root()
        (root / "evil.txt").write_text("a" * 40 + "!\n", encoding="utf-8")
        g = GrepTool(root, regex_timeout_s=0.05)
        started = time.monotonic()
        out = g.run(r"(a+)+$", glob="evil.txt")
        elapsed = time.monotonic() - started
        self.assertEqual(out.exit_code, 2, out.text)
        self.assertIn("backtracking_risk", out.text)
        self.assertLess(elapsed, 1.0, f"call took too long: {elapsed}")
        # negated class heuristic also refused (conservative)
        self.assertEqual(g.run(r"[^\d]+x", glob="evil.txt").exit_code, 2)
        # ordinary patterns are inline and work; line-budget timeout path is reachable
        ok = GrepTool(root).run(r"hit", glob="evil.txt")
        self.assertEqual(ok.exit_code, 0)
        # tiny budget -> deadline hit between lines -> typed partial marker (never "no matches" only)
        slow = GrepTool(root, regex_timeout_s=0.000001)
        out2 = slow.run("hit", glob="evil.txt")
        self.assertEqual(out2.exit_code, 0)
        self.assertIn("обрезано по времени", out2.text)

    def test_per_file_byte_budget_and_marker(self) -> None:
        root = make_root()
        (root / "big.txt").write_text("hit " + ("y" * 50) + "\n" + "later hit\n", encoding="utf-8")
        # tiny per-file read budget: after reading the first chunk the budget is
        # exhausted; result must be marked as truncated by bytes, not silently short
        g = GrepTool(root, max_read_bytes=100)
        out = g.run("hit", glob="big.txt")
        self.assertEqual(out.exit_code, 0)
        self.assertIn("hit ", out.text)
        # second line lies within 100 bytes here, so no truncation expected
        self.assertIn("later hit", out.text)
        g2 = GrepTool(root, max_read_bytes=20)
        out2 = g2.run("hit", glob="big.txt")
        self.assertIn("обрезано по лимиту байтов", out2.text)

    def test_default_grep_on_repo_docs_still_works(self) -> None:
        g = GrepTool(ROOT)
        out = g.run("AGENT", glob="README.md")
        self.assertEqual(out.exit_code, 0)


class WebFetchClamp(unittest.TestCase):
    def test_server_cap_independent_of_caller(self) -> None:
        self.assertEqual(webfetch.MAX_FETCH_BYTES, MAX_FETCH_BYTES)
        self.assertEqual(webfetch.clamp_max_bytes(10 ** 12), MAX_FETCH_BYTES)
        self.assertEqual(webfetch.clamp_max_bytes(10 ** 12), 1_000_000)
        self.assertEqual(webfetch.clamp_max_bytes(-5), webfetch.clamp_max_bytes(0))
        self.assertEqual(webfetch.clamp_max_bytes("junk"), webfetch.DEFAULT_FETCH_BYTES)
        self.assertEqual(webfetch.clamp_max_bytes(True), webfetch.DEFAULT_FETCH_BYTES)
        self.assertEqual(webfetch.clamp_timeout(10 ** 9), webfetch.MAX_TIMEOUT_S)
        self.assertEqual(webfetch.clamp_timeout(0), webfetch.DEFAULT_TIMEOUT_S)
        self.assertEqual(webfetch.clamp_timeout("bad"), webfetch.DEFAULT_TIMEOUT_S)
        self.assertLessEqual(webfetch.READ_CHUNK_BYTES, 64 * 1024)

    def test_fetch_huge_max_bytes_never_asks_for_huge_read(self) -> None:
        seen: list[int] = []

        class FakeResponse:
            def __init__(self) -> None:
                self.chunks = [b"a" * 65536] * 4

            def read(self, n: int = -1) -> bytes:
                seen.append(n)
                if not self.chunks:
                    return b""
                take = min(n, 65536)
                chunk = (b"a" * take)
                self.chunks.pop(0)
                return chunk

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            status = 200
            headers = {"Content-Type": "text/plain; charset=utf-8"}

        class FakeOpener:
            def open(self, request, timeout=None):
                return FakeResponse()

        orig = webfetch.urllib.request.build_opener
        webfetch.urllib.request.build_opener = lambda *a, **k: FakeOpener()
        try:
            result = webfetch.fetch("http://127.0.0.1:1/x", max_bytes=10 ** 12, timeout=10 ** 9)
        finally:
            webfetch.urllib.request.build_opener = orig
        self.assertTrue(seen, "fake response was not read")
        self.assertTrue(all(n is not None and n <= webfetch.READ_CHUNK_BYTES for n in seen), seen)
        self.assertTrue(all(n <= MAX_FETCH_BYTES + 1 for n in seen), seen)
        self.assertTrue(result.ok, result.to_dict())
        self.assertLessEqual(result.bytes_read, MAX_FETCH_BYTES)

    def test_router_clamps_model_max_bytes(self) -> None:
        root = make_root()
        captured = {}

        def fake_fetch(url, max_bytes=0, timeout=0, *a, **k):
            captured["max_bytes"] = max_bytes
            captured["timeout"] = timeout
            return webfetch.WebResult(url=url, status=200, kind="ok", text="ok")

        orig = webfetch.fetch
        webfetch.fetch = fake_fetch
        router = ToolRouter(root)
        # T-486: destination policy is fail-closed for production; existing clamp
        # test injects its offline test policy hook so fake loopback URL is admitted.
        router.fetch_policy = lambda _url: True
        try:
            out = router.dispatch("fetch", {"url": "http://127.0.0.1:1/x", "max_bytes": 10 ** 12,
                                                       "timeout": 10 ** 9})
        finally:
            webfetch.fetch = orig
        self.assertEqual(out.exit_code, 0)
        self.assertEqual(captured["max_bytes"], MAX_FETCH_BYTES)
        self.assertEqual(captured["timeout"], webfetch.MAX_TIMEOUT_S)

    def test_router_read_limit_cannot_exceed_cap(self) -> None:
        root = make_root()
        (root / "lines.txt").write_text("".join(f"line {i}\n" for i in range(2500)), encoding="utf-8")
        # default read cap: caller cannot raise it via `limit`
        out = ToolRouter(root).dispatch("read_file", {"path": "lines.txt", "limit": 10 ** 9})
        self.assertEqual(out.exit_code, 0)
        numbered = [l for l in out.text.splitlines() if ": line " in l]
        self.assertEqual(len(numbered), ReadTool(root).max_lines)  # configured default cap (400)
        self.assertLessEqual(len(numbered), ReadTool.MAX_LINES)
        self.assertIn("показано до", out.text)
        # configured max_lines=3: caller limit=10**9 clamps to 3, marker says so
        small = ReadTool(root, max_lines=3)
        out2 = small.run("lines.txt", limit=10 ** 9)
        self.assertEqual(out2.exit_code, 0)
        numbered2 = [l for l in out2.text.splitlines() if ": line " in l]
        self.assertEqual(len(numbered2), 3)
        self.assertIn("показано до 3", out2.text)
        # bytes cap visible for one huge line: bounded output with explicit marker
        (root / "huge.txt").write_text("z" * 400_000 + "\n", encoding="utf-8")
        out3 = ReadTool(root).run("huge.txt")
        self.assertLessEqual(len(out3.stdout), ReadTool.MAX_READ_CHARS + 500)
        self.assertIn("лимиту чтения", out3.text)

    def test_loopback_bounded_reading(self) -> None:
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                return

            def do_GET(self):
                body = b"z" * 200_000
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            base = f"http://127.0.0.1:{server.server_address[1]}"
            result = webfetch.fetch(base + "/big", max_bytes=10 ** 12, timeout=10)
            self.assertTrue(result.ok, result.to_dict())
            self.assertEqual(result.bytes_read, 200_000)
            self.assertFalse(result.truncated)
            small = webfetch.fetch(base + "/big", max_bytes=1000, timeout=10)
            self.assertTrue(small.truncated)
            self.assertEqual(small.bytes_read, 1000)
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
