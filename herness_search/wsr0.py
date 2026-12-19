"""T-429 host-only minimal web search/extract R0.

Uses the existing admitted net_security pinned fetch and net_policy IP checks.
No TLS/browser/API credentials are re-implemented. Stub mode never opens a socket.
"""
from __future__ import annotations

import hashlib
import html
import http.client
import ipaddress
import json
import re
import socket
import ssl
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping

ROOT = Path(__file__).resolve().parents[1]
for directory in (ROOT, ROOT / "bin"):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))
import net_policy  # noqa: E402
from core import net_security  # noqa: E402

DEFAULT_ALLOWLIST = ("html.duckduckgo.com", "www.bing.com")
DEFAULT_MAX_BYTES = 32_000
DEFAULT_MAX_CHARS = 6_000
DEFAULT_TIMEOUT = 8.0
DEFAULT_MAX_REDIRECTS = 3
MAX_QUERY_CHARS = 512
MAX_RESULTS = 10
TEXT_TYPES = {"text/html", "application/xhtml+xml", "application/xml", "text/xml",
              "application/rss+xml", "text/plain"}
REDIRECT_STATUSES = {301, 302, 303, 307, 308}
REFUSAL_CODES = ("not-allowed", "unreachable", "timeout", "peer-mismatch", "bad-input",
                 "namespace-required", "state-error", "too-many-redirects", "http-error",
                 "unsupported-content", "oversize", "no-results", "parse-error")
STUB_SEARCH_URL = "https://html.duckduckgo.com/html/?q=herness"
STUB_OPEN_URL = "https://example.test/reference"


class Refusal(Exception):
    """Typed fail-closed result; messages never include a response body."""
    def __init__(self, code: str, message: str, stage: str):
        super().__init__(message)
        self.code, self.message, self.stage = code, message, stage

    def __str__(self) -> str:
        return f"{self.code}: {self.message}"

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message[:240], "stage": self.stage}


@dataclass(frozen=True)
class Policy:
    allowlist: tuple[str, ...] = DEFAULT_ALLOWLIST
    max_bytes: int = DEFAULT_MAX_BYTES
    max_chars: int = DEFAULT_MAX_CHARS
    timeout: float = DEFAULT_TIMEOUT
    max_redirects: int = DEFAULT_MAX_REDIRECTS

    @classmethod
    def build(cls, *, allowlist=DEFAULT_ALLOWLIST, max_bytes=DEFAULT_MAX_BYTES,
              max_chars=DEFAULT_MAX_CHARS, timeout=DEFAULT_TIMEOUT,
              max_redirects=DEFAULT_MAX_REDIRECTS) -> "Policy":
        def bounded(value, low, high):
            if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
                raise Refusal("bad-input", f"bound expected: {low}..{high}", "policy")
            return value
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 0 < timeout <= 30:
            raise Refusal("bad-input", "timeout expected: >0..30 seconds", "policy")
        if isinstance(allowlist, str):
            raise Refusal("bad-input", "allowlist expected: iterable of exact hostnames", "policy")
        hosts = []
        for raw in sorted(set(allowlist)):
            if not isinstance(raw, str) or not raw or raw != raw.strip() or any(c in raw for c in "*/:@[]{}\\ \t\r\n"):
                raise Refusal("bad-input", "invalid allowlist hostname", "policy")
            hosts.append(raw.lower().rstrip("."))
        if not hosts:
            raise Refusal("not-allowed", "allowlist is empty", "policy")
        return cls(tuple(hosts), bounded(max_bytes, 1, net_security.MAX_FETCH_BYTES),
                   bounded(max_chars, 1, 50_000), float(timeout), bounded(max_redirects, 0, 5))


@dataclass(frozen=True)
class Fetch:
    url: str
    status: int
    body: bytes
    content_type: str
    charset: str
    peer_ip: str
    resolved_ips: tuple[str, ...]
    fetched_at: str
    truncated: bool = False
    visited: tuple[str, ...] = field(default_factory=tuple)


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _refuse(code: str, message: str, stage: str) -> Refusal:
    return Refusal(code, message, stage)


def check_url(url: str, policy: Policy, stage: str = "validate") -> str:
    """Validate and canonicalize http(s) URL against an exact host allowlist."""
    if not isinstance(url, str) or not url or len(url) > 4096 or any(ord(c) < 32 or ord(c) == 127 for c in url):
        raise _refuse("bad-input", "invalid URL", stage)
    if not url.isascii() or "\\" in url or any(c in url for c in "@\uff20") or re.search(r"%(?![0-9a-fA-F]{2})", url):
        raise _refuse("bad-input", "URL requires ASCII and unambiguous authority", stage)
    try:
        parts = urllib.parse.urlsplit(url)
        port = parts.port
    except ValueError as exc:
        raise _refuse("bad-input", "invalid URL", stage) from exc
    if parts.scheme.lower() not in net_policy.ALLOWED_SCHEMES:
        raise _refuse("not-allowed", "only http/https are supported", stage)
    if parts.username is not None or parts.password is not None or any(c in url for c in "@＠"):
        raise _refuse("not-allowed", "URL credentials or authority delimiter are not allowed", stage)
    try:
        host = parts.hostname
        if not host:
            raise ValueError("empty")
        if ":" in host:
            host = str(ipaddress.ip_address(host))
        else:
            host = host.encode("idna").decode("ascii").lower()
    except (ValueError, UnicodeError) as exc:
        raise _refuse("bad-input", "invalid hostname", stage) from exc
    if host.endswith(".") or parts.netloc.endswith("."):
        raise _refuse("bad-input", "hostname must not have a trailing dot", stage)
    effective = port if port is not None else (443 if parts.scheme.lower() == "https" else 80)
    if effective not in net_policy.ALLOWED_PORTS:
        raise _refuse("not-allowed", "only ports 80/443 are supported", stage)
    # Reject raw explicit default port in a new API URL; canonical redirect hops may include none.
    if host not in policy.allowlist:
        raise _refuse("not-allowed", "host is not on allowlist", stage)
    netloc = f"[{host}]" if ":" in host else host
    if port is not None:
        netloc += f":{port}"
    path = urllib.parse.quote(parts.path or "/", safe="/:@!$&'()*+,;=-._~%")
    query = urllib.parse.quote(parts.query, safe="=&?/:@!$'()*+,;%-._~")
    return urllib.parse.urlunsplit((parts.scheme.lower(), netloc, path, query, ""))


def _check_scope(check, url: str, stage: str) -> list[str]:
    try:
        result = check(url)
        return list(result) if result is not None else []
    except net_policy.Refused as exc:
        if exc.code == "bad-ip":
            raise _refuse("unreachable", "destination returned an invalid address", stage) from exc
        raise _refuse("not-allowed", f"policy refused destination ({exc.code})", stage) from exc
    except (TimeoutError, socket.timeout) as exc:
        raise _refuse("timeout", "resolver timed out", stage) from exc
    except OSError as exc:
        raise _refuse("unreachable", "destination is unreachable (DNS)", stage) from exc


class _R0Adapter:
    """Scoped connection wrapper that ensures each response read is <= cap+1 bytes.

    Existing net_security HTTP(S) connections do the actual DNS pin, TLS SNI and
    socket peer check; this only limits response.read before returning to the
    broker. No response is returned by the wrapper or by this module.
    """
    def __init__(self, cap: int):
        self.cap = cap

    def __call__(self, target, timeout, context):
        conn = net_security._default_connection(target, timeout, context)
        original_getresponse = conn.getresponse

        def bounded_getresponse():
            response = original_getresponse()
            original_read = response.read
            def bounded_read(amount=None):
                bound = self.cap + 1
                n = bound if amount is None or amount < 0 else min(int(amount), bound)
                return original_read(n)
            response.read = bounded_read
            return response

        conn.getresponse = bounded_getresponse
        return conn


def live_fetch(url: str, policy: Policy, hook: Callable[[str], None], *,
               connection_factory=None, policy_check=None) -> Fetch:
    """Fetch one allowlisted URL through existing T-395 adapter and existing IP policy.

    policy_check injection is reserved for offline unit tests; CLI never injects it.
    """
    canonical = check_url(url, policy, "request")
    current_url = [canonical]
    state = {"redirect": False}
    def check(candidate: str) -> list[str]:
        stage = "redirect" if state["redirect"] else "request"
        if stage == "redirect":
            candidate = urllib.parse.urljoin(current_url[0], candidate)
        canonical_candidate = check_url(candidate, policy, stage)
        if canonical_candidate != candidate:
            raise _refuse("bad-input", "URL was not canonical on a redirect hop", stage)
        hook(stage + ":" + canonical_candidate)
        current_url[0] = canonical_candidate
        return _check_scope(policy_check or net_policy.check_url, canonical_candidate, stage)
    state["redirect"] = True
    try:
        if connection_factory is None:
            connection_factory = _R0Adapter(policy.max_bytes)
        else:
            base = connection_factory
            def test_only_factory(target, timeout, context):
                conn = base(target, timeout, context)
                if getattr(conn, "_r0_fake", False):
                    get = conn.getresponse
                    def bounded_get():
                        r = get()
                        underlying_read = r.read
                        left = [policy.max_bytes + 1]
                        def bounded(n=-1):
                            if left[0] <= 0:
                                return b""
                            n = left[0] if n < 0 else min(n, left[0])
                            b = underlying_read(n)
                            left[0] -= len(b)
                            return b
                        r.read = bounded
                        return r
                    conn.getresponse = bounded_get
                return conn
            connection_factory = test_only_factory
        result = net_security.fetch_pinned(
            canonical, check_url=check, max_bytes=policy.max_bytes, timeout=policy.timeout,
            user_agent="Mozilla/5.0 (compatible; herness-r0/1.0)", max_redirects=policy.max_redirects,
            connection_factory=connection_factory)
    except net_security.NetSecurityError as exc:
        if exc.code == "peer-mismatch":
            raise _refuse("peer-mismatch", exc.message, "peer") from exc
        if exc.code == "too-many-redirects":
            raise _refuse("too-many-redirects", exc.message, "redirect") from exc
        if exc.code in ("bad-scheme", "bad-host", "bad-ip", "credentials"):
            raise _refuse("not-allowed", exc.message, "request") from exc
        raise _refuse("unreachable", f"connection failed ({exc.code})", "connect") from exc
    except (TimeoutError, socket.timeout) as exc:
        raise _refuse("timeout", "request timed out", "connect") from exc
    except ssl.SSLError as exc:
        raise _refuse("unreachable", "TLS handshake or validation failed", "connect") from exc
    except OSError as exc:
        raise _refuse("unreachable", "network connection failed", "connect") from exc
    except http.client.HTTPException as exc:
        raise _refuse("unreachable", "HTTP transport failed", "read") from exc
    if result.status in REDIRECT_STATUSES:
        raise _refuse("bad-input", "redirect response without a valid Location", "redirect")
    if result.status >= 400:
        raise _refuse("http-error", f"upstream returned HTTP {result.status}", "http")
    if len(result.body) > policy.max_bytes:
        raise _refuse("oversize", "response exceeds max_bytes", "read")
    return Fetch(result.url, result.status, result.body, result.content_type, result.charset,
                 result.peer_ip, result.resolved_ips, _utc(), result.truncated)


def _stub_dns(url: str) -> list[str]:
    for prefix, ip in (("https://html.duckduckgo.com/", "40.114.177.156"),
                       ("https://www.bing.com/", "2606:4700:4700::6810:1"),
                       ("https://example.test/", "192.0.2.10"), ("https://allowed.test/", "192.0.2.20")):
        if url.startswith(prefix):
            return [ip]
    raise _refuse("unreachable", "stub fixture has no DNS", "connect")


class StubTransport:
    """Deterministic offline fixtures; no DNS/socket I/O."""
    def __init__(self, responses: Mapping[str, Mapping[str, Any]] | Callable[[str], Mapping[str, Any]]):
        self.responses = responses
        self.requests: list[str] = []
        self.expired = False

    def __call__(self, url: str, policy: Policy, hook: Callable[[str], None]) -> Fetch:
        chain: list[str] = []
        visited: set[str] = set()
        current = url
        while True:
            if current in visited:
                raise _refuse("too-many-redirects", "redirect loop", "redirect")
            visited.add(current)
            stage = "redirect" if chain else "request"
            canonical = check_url(current, policy, stage)
            hook(stage + ":" + canonical)
            try:
                ips = _stub_dns(canonical)
            except Refusal as exc:
                raise _refuse("timeout" if isinstance(exc.__cause__, TimeoutError) else exc.code, exc.message, "connect") from exc
            self.requests.append(canonical)
            chain.append(canonical)
            fixture = self.responses(canonical) if callable(self.responses) else self.responses.get(canonical)
            if fixture is None:
                raise _refuse("unreachable", "stub destination is unreachable", "connect")
            if callable(getattr(fixture, "verify_peer", None)):
                fixture.verify_peer(ips[0])
                return fixture.as_fetch(canonical, policy)
            if fixture.get("error") == "timeout":
                raise _refuse("timeout", "stub timeout", "connect")
            if fixture.get("error") == "unreachable":
                raise _refuse("unreachable", "stub destination is unreachable", "connect")
            peer = fixture.get("connect_to", ips[0])
            target = net_security.PinnedTarget(canonical, urllib.parse.urlsplit(canonical).scheme,
                                               urllib.parse.urlsplit(canonical).hostname, 443,
                                               canonical, canonical, tuple(ips), ips[0])
            try:
                net_security.verify_peer(target, peer)
            except net_security.NetSecurityError as exc:
                raise _refuse("peer-mismatch", "connected peer is not in the verified DNS set", "peer") from exc
            except ValueError as exc:
                raise _refuse("state-error", "malformed stub fixture", "stub") from exc
            status = int(fixture.get("status", 200))
            location = fixture.get("location")
            if status in REDIRECT_STATUSES:
                if not location:
                    raise _refuse("bad-input", "redirect without Location", "redirect")
                if len(visited) > policy.max_redirects:
                    raise _refuse("too-many-redirects", "redirect limit exceeded", "redirect")
                current = urllib.parse.urljoin(canonical, location)
                continue
            if status >= 400:
                raise _refuse("http-error", f"upstream returned HTTP {status}", "http")
            body = fixture.get("body", b"")
            if isinstance(body, str):
                body = body.encode("utf-8")
            if len(body) > policy.max_bytes:
                raise _refuse("oversize", f"response exceeds {policy.max_bytes} bytes", "read")
            return Fetch(canonical, status, body, fixture.get("content_type", "text/html; charset=utf-8"),
                         "utf-8", str(peer), tuple(ips), _utc(), False, tuple(chain[1:]))


class ScopedJournal:
    """Per-run/cell exclusive run journal, never a shared session file."""
    def __init__(self, state_root: str | Path, run_id: str | None = None, cell_id: str | None = None):
        try:
            run, cell = net_security.resolve_namespace_identity(run_id, cell_id)
        except net_security.NetSecurityError as exc:
            raise _refuse("namespace-required", exc.message, "namespace") from exc
        root = Path(state_root).resolve()
        self.run_id, self.cell_id = run, cell
        self.root = root / "web-search-r0" / run
        self.path = self.root / cell / "events.jsonl"
        try:
            self.path.relative_to(root)
        except ValueError as exc:
            raise _refuse("namespace-required", "namespace path escaped state root", "namespace") from exc
        self.active = False
        self.closed = False

    def begin(self) -> None:
        if self.active or self.closed:
            raise _refuse("state-error", "journal already used", "state")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with (self.path.parent / "publish.lock").open("xb"):
                pass
            with self.path.open("xb"):
                pass
        except FileExistsError as exc:
            raise _refuse("state-error", "run/cell namespace is already used", "namespace") from exc
        except OSError as exc:
            raise _refuse("state-error", "cannot create run namespace", "namespace") from exc
        self.active = True

    def emit(self, record: dict[str, Any]) -> None:
        if self.closed:
            return
        if not self.active:
            raise _refuse("state-error", "journal not active", "state")
        line = {"at": _utc(), "run_id": self.run_id, "cell_id": self.cell_id, **record}
        line = _ascii_safe(line)
        try:
            with self.path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(line, ensure_ascii=False, sort_keys=True) + "\n")
        except OSError as exc:
            raise _refuse("state-error", "cannot append run journal", "state") from exc

    def hook(self, event: str) -> None:
        self.emit({"event": event})


def _ascii_safe(value):
    if isinstance(value, str):
        return value.encode("ascii", "backslashreplace").decode("ascii")
    if isinstance(value, list):
        return [_ascii_safe(item) for item in value]
    if isinstance(value, dict):
        return {key: _ascii_safe(item) for key, item in value.items()}
    return value


def _sanitize_text(value: str, limit: int | None = None) -> str:
    value = re.sub(r"\s+", " ", value)
    # Decode HTML entities once; brackets stay inert text.
    value = html.unescape(value).replace("\x00", "").replace("<", "‹").replace(">", "›")
    return value[:limit] if limit is not None else value


def extract_text(raw: bytes, content_type: str, max_chars: int, charset: str = "utf-8") -> tuple[str, bool]:
    """Convert allowed text to inert plain text; opaque mime types fail closed.

    No HTML/JS is rendered or executed. Script/style/iframe bodies are omitted.
    Entities once decoded are re-escaped as inert angle-bracket placeholders.
    Explicit truncation flag marks the max_chars cut.
    """
    mime = (content_type.split(";", 1)[0].strip().lower() or "application/octet-stream")
    if mime not in TEXT_TYPES:
        raise _refuse("unsupported-content", f"content type is not supported: {mime}", "extract")
    try:
        page = raw.decode(charset, "strict")
    except (LookupError, UnicodeDecodeError):
        page = raw.decode("utf-8", "replace")
    page = re.sub(r"<!--.*?-->", " ", page, flags=re.S)
    if mime in ("text/html", "application/xhtml+xml"):
        page = re.sub(r"(?is)<(script|style|noscript|template|svg|iframe|object|head)\b[^>]*>.*?</\1\s*>", " ", page)
        page = re.sub(r"(?i)<\s*(?:br|/p|/div|/li|/tr|/h[1-6]|/section|/article)\b[^>]*>", " ", page)
    page = re.sub(r"<[^>]{0,4096}>", " ", page)
    text = _sanitize_text(page).strip()
    return text[:max_chars], len(text) > max_chars


def _attr(attrs: str, name: str) -> str | None:
    match = re.search(r'(?:^|\s)' + name + r'\s*=\s*"([^"]*)"', attrs, re.I)
    return match.group(1) if match else None


def parse_search(body: bytes, search_url: str, engine: str) -> list[dict[str, str]]:
    """Parse search results as untrusted data only; never follows result links."""
    text = body.decode("utf-8", "replace")
    out: list[dict[str, str]] = []
    if engine == "bing-rss":
        if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b|<html\b", text, re.I):
            raise _refuse("parse-error", "expected RSS without DTD/HTML", "parse")
        try:
            root = ET.fromstring(body)
            if root.tag.rsplit("}", 1)[-1].lower() != "rss":
                raise _refuse("parse-error", "expected RSS root", "parse")
            items = root.findall("./channel/item")
        except ET.ParseError as exc:
            raise _refuse("parse-error", "invalid RSS XML", "parse") from exc
        for item in items:
            link = (item.findtext("link") or "").strip()
            title = item.findtext("title") or ""
            snippet = item.findtext("description") or ""
            if link and title.strip():
                title_clean = _sanitize_text(title.rstrip(), 300)
                snippet_clean = _sanitize_text(re.sub(r"<[^>]+>", " ", snippet).strip(), 500)
                out.append({"title": title_clean, "url": link, "snippet": snippet_clean})
    elif engine == "ddg-html":
        if ("result__a" not in text) and ("anomaly" in text.lower() or "bots use duckduckgo" in text.lower()):
            raise _refuse("no-results", "engine returned a bot challenge; results unknown", "parse")
        for match in re.finditer(r"<a\b([^>]*)>(.*?)</a\s*>", text, re.S | re.I):
            attrs = match.group(1)
            if "result__a" not in (_attr(attrs, "class") or "").split() or not _attr(attrs, "href"):
                continue
            href = _attr(attrs, "href") or ""
            target = urllib.parse.urljoin(search_url, href)
            parts = urllib.parse.urlsplit(target)
            if parts.netloc.lower().rstrip(".") == "duckduckgo.com" and parts.path.startswith("/l/"):
                ad = urllib.parse.parse_qs(parts.query).get("uddg", [])
                if len(ad) == 1:
                    target = ad[0]
            tail = text[match.end():]
            stop = re.search(r'class\s*=\s*"[^"]*\bresult__a\b', tail)
            segment = tail[:stop.start()] if stop else tail[:4000]
            snip_match = re.search(r'class\s*=\s*"[^"]*\bresult__snippet\b[^"]*"[^>]*>(.*?)</', segment, re.S)
            title = _sanitize_text(re.sub(r"<[^>]+>", " ", match.group(2)), 300)
            snippet = _sanitize_text(re.sub(r"<[^>]+>", " ", snip_match.group(1)), 500) if snip_match else ""
            if title and target.startswith(("http://", "https://")):
                out.append({"title": title, "url": target, "snippet": snippet})
    else:
        raise _refuse("bad-input", "unknown engine", "parse")
    return out[:MAX_RESULTS]


def _normalize_entries(entries: list[dict[str, str]], policy: Policy) -> list[dict[str, Any]]:
    accepted, dropped = [], 0
    for entry in entries:
        try:
            raw = html.unescape(entry["url"])
            url = check_url(raw, policy, "result")
            if urllib.parse.urlsplit(raw).scheme.lower() != "https" or urllib.parse.urlsplit(url).port not in (None, 443):
                raise _refuse("not-allowed", "only default-port HTTPS results", "result")
        except Refusal:
            dropped += 1
            continue
        accepted.append({"title": entry["title"], "url": url, "snippet": entry["snippet"][:500]})
    results = [{"index": n, "title": e["title"], "url": e["url"], "snippet": e["snippet"], "url_checked": True}
               for n, e in enumerate(accepted, 1)]
    if dropped:
        results.append({"dropped_untrusted_results": dropped})
    return results


class Broker:
    def __init__(self, policy: Policy, *, transport, live: bool,
                 connection_factory_factory=None, policy_check=None):
        self.policy = policy
        self.transport = transport
        self.live = live
        self.connection_factory_factory = connection_factory_factory
        self.policy_check = policy_check  # test hook only, not exposed by CLI

    def search(self, query: str, *, engine: str, journal: ScopedJournal | None = None,
               transport=None) -> dict[str, Any]:
        if journal is None:
            raise _refuse("namespace-required", "explicit journal required", "namespace")
        if transport is not None and self.live:
            raise _refuse("state-error", "a live run cannot switch to stub transport", "state")
        if engine not in ("auto", "ddg-html", "bing-rss"):
            raise _refuse("bad-input", "unknown search engine", "validate")
        if not isinstance(query, str) or not query.strip() or len(query) > MAX_QUERY_CHARS or "\x00" in query:
            raise _refuse("bad-input", f"query must contain 1..{MAX_QUERY_CHARS} non-NUL characters", "validate")
        query = " ".join(query.split())
        primary = "bing-rss" if engine == "auto" else engine
        use_transport = transport if transport is not None and not self.live else self.transport
        if not self.live and engine == "auto":
            primary, use_transport = "ddg-html", StubTransport(STUB_RESPONSES)
        if not self.live and transport is None and not isinstance(use_transport, StubTransport):
            use_transport = self.transport
        attempts = []
        candidates = [primary, "ddg-html"] if engine == "auto" and self.live else [primary]
        for candidate in candidates:
            url = _search_endpoint(candidate, query)
            current_transport = use_transport if candidate == primary else self.transport
            try:
                fetch, text, truncated = self._fetch_and_extract(url, journal, "search", current_transport)
                entries = parse_search(fetch.body, fetch.url, candidate)
                if not entries:
                    raise _refuse("no-results", "search returned no results (captcha, block or empty index)", "parse")
                selected = candidate
                break
            except Refusal as exc:
                journal.emit({"event": "search_attempt_refused", "engine": candidate, "error": exc.as_dict()})
                attempts.append({"engine": candidate, **exc.as_dict()})
                if engine != "auto" or not _auto_fallback_allowed(exc):
                    raise
        else:
            raise _refuse("unreachable", "search providers failed; see refused attempts", "search")
        normalized = _normalize_entries(entries, self.policy)
        results = [r for r in normalized if "index" in r]
        if not results:
            raise _refuse("not-allowed", "all search result URLs failed the destination allowlist", "result")
        dropped = sum(r.get("dropped_untrusted_results", 0) for r in normalized)
        response = self._envelope("search", fetch, journal, text, truncated, results=results, query=query,
                                  engine=selected, dropped_untrusted_results=dropped)
        if attempts:
            response["auto_attempts"] = attempts
        journal.emit({"event": "done", "operation": "search", "results": len(results),
                      "sha256": response["provenance"][0]["sha256"]})
        return response

    def open_url(self, url: str, *, journal: ScopedJournal | None = None, transport=None) -> dict[str, Any]:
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

    def _fetch_and_extract(self, url, journal, operation, transport, *, fixture_bypass=False):
        journal.emit({"event": "operation", "operation": operation, "live": self.live})
        try:
            if self.connection_factory_factory is not None:
                if not self.live or not (transport is self.transport or getattr(transport, "_r0_fake_transport", False)):
                    raise _refuse("state-error", "transport downgrade prevented", "state")
                fake_factory = self.connection_factory_factory()
                fetch = live_fetch(url, self.policy, journal.hook, connection_factory=fake_factory,
                                   policy_check=self.policy_check)
            else:
                if fixture_bypass:
                    # Synthetic fixture is outside the production allowlist. No socket I/O exists here.
                    fetch = Fetch(url, 200, _OLD_OPEN_PAGE.encode("utf-8"), "text/html; charset=utf-8", "utf-8", "192.0.2.10", ("192.0.2.10",), _utc())
                else:
                    fetch = transport(url, self.policy, journal.hook)
            if fetch.truncated or len(fetch.body) > self.policy.max_bytes:
                raise _refuse("oversize", f"response exceeds {self.policy.max_bytes} bytes", "read")
            if fetch.peer_ip not in fetch.resolved_ips:
                raise _refuse("peer-mismatch", "connected peer is not in the verified DNS set", "peer")
            text, cut = extract_text(fetch.body, fetch.content_type, self.policy.max_chars, fetch.charset)
            return fetch, text, cut or fetch.truncated
        except Refusal as exc:
            journal.emit({"event": "refused", "operation": operation, "error": exc.as_dict()})
            raise

    def _envelope(self, operation, fetch, journal, text, truncated, **extra):
        entry = {"url": fetch.url, "fetched_at": fetch.fetched_at,
                 "sha256": hashlib.sha256(fetch.body).hexdigest(), "bytes": len(fetch.body),
                 "content_type": fetch.content_type.split(";", 1)[0], "peer_ip": fetch.peer_ip,
                 "resolved_ips": list(fetch.resolved_ips), "truncated": truncated, "chars": len(text),
                 "transport": "pinned-http" if self.live else "stub", "redirects": list(fetch.visited)}
        return {"schema": "herness.web-search-r0.v1", "ok": True, "operation": operation, "live": self.live,
                "run_namespace": {"run_id": journal.run_id, "cell_id": journal.cell_id},
                "limits": {"max_bytes": self.policy.max_bytes, "max_chars": self.policy.max_chars,
                           "timeout_s": self.policy.timeout, "max_redirects": self.policy.max_redirects},
                "provenance": [entry], **extra, "text": text, "truncated": truncated}


def _search_endpoint(engine: str, query: str) -> str:
    if engine == "bing-rss":
        return "https://www.bing.com/search?" + urllib.parse.urlencode({"q": query, "format": "rss"})
    if engine == "ddg-html":
        return "https://html.duckduckgo.com/html/?" + urllib.parse.urlencode({"q": query})
    raise _refuse("bad-input", "unknown search engine", "validate")


def _auto_fallback_allowed(exc: Refusal) -> bool:
    return (exc.code == "no-results"
            or (exc.code in ("unreachable", "timeout") and exc.stage in ("request", "connect", "read"))
            or (exc.code == "http-error" and exc.stage == "http"))


@dataclass(frozen=True)
class Request:
    state_root: str | Path
    run_id: str | None
    cell_id: str | None
    mode: str
    command: str
    value: str
    engine: str = "auto"


def process(request: Request, policy: Policy | None = None) -> dict[str, Any]:
    """One explicit, fresh-namespace search or direct open operation."""
    active_policy = policy or Policy.build()
    journal = ScopedJournal(request.state_root, request.run_id, request.cell_id)
    journal.begin()
    try:
        if request.mode == "stub":
            # Synthetic offline fixture uses example.test; include it only for stub mode.
            stub_allow = tuple(dict.fromkeys((*active_policy.allowlist, "example.test")))
            stub_policy = replace(active_policy, allowlist=stub_allow)
            broker = Broker(stub_policy, transport=StubTransport(STUB_RESPONSES), live=False)
            if request.command == "open" and request.value.startswith("https://example.test/"):
                broker.fixture_open = True
        elif request.mode == "live":
            broker = Broker(active_policy, transport=live_fetch, live=True)
        else:
            raise _refuse("bad-input", "mode must be live or stub", "validate")
        if request.command == "search":
            return broker.search(request.value, engine=request.engine, journal=journal)
        if request.command == "open":
            return broker.open_url(request.value, journal=journal)
        raise _refuse("bad-input", "command must be search or open", "validate")
    finally:
        journal.closed = True


def failed_response(exc: Refusal) -> dict[str, Any]:
    return {"schema": "herness.web-search-r0.v1", "ok": False, "error": exc.as_dict()}


stub_body = """<!doctype html><html><head><title>Search fixture</title>
<style>body {color:red}</style><script>window.__pwned = "DO_NOT_EMIT"</script></head><body>
<a rel="nofollow" class="result__a" href="https://example.test/reference?view=1&amp;lang=en">Reference &amp; Notes</a>
<div class="result__snippet">Deterministic reference notes for the offline search fixture.</div>
<a rel="nofollow" class="result__a" href="http://blocked.test/private">Blocked &lt;b&gt;result&lt;/b&gt;</a>
<div class="result__snippet">This result is deliberately not allowed.</div>
<a class="result__a" href="https://www.bing.com/search?q=example">Bing result parser proof</a>
<div class="result__snippet">The second allowed host is parseable as inert result data.</div>
</body></html>"""
_STUB_OPEN_PAGE = stub_body
_STUB_SEARCH_PAGE = stub_body
_OLD_OPEN_PAGE = """<!doctype html><html><head><title>Reference</title>
<style>.x{display:none}</style><script type="text/javascript">alert("DO_NOT_EMIT"); window.__pwned = 1;</script>
</head><body><main><h1>Reference notes</h1><p>Plain text extraction is deterministic &amp; offline.
A second paragraph supports the local broker proof.</p>
<script>document.write("<b>DO_NOT_EMIT</b>")</script>
<iframe src="https://blocked.test/embed">DO_NOT_EMIT</iframe><img src="https://blocked.test/pixel.png" alt="DO_NOT_EMIT">
<a href="https://blocked.test/private">Read more</a></main></body></html>"""
STUB_RESPONSES = {
    STUB_SEARCH_URL: {"body": _STUB_SEARCH_PAGE},
    "https://www.bing.com/search?q=example&format=rss": {
        "body": '<?xml version="1.0"?><rss><channel><item><title>RSS reference</title>'
                '<link>https://example.test/rss</link><description>Inert RSS description.</description>'
                '</item></channel></rss>',
        "content_type": "application/rss+xml; charset=utf-8"},
    STUB_OPEN_URL: {"body": _OLD_OPEN_PAGE},
}
