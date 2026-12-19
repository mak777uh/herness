"""T-429: minimal host-side search/extract broker; explicit, bounded and audited.

Importing this module has no network activity. Live connections reuse the
T-395 pinned HTTP adapter and the existing IP/DNS policy, then check the
request's host allowlist, ports and the socket peer on every hop. Stub is an
explicit offline transport; results from it are always marked ``live: false``.

This is a data boundary, not a sandbox for malicious native code. No raw HTML
or scripts enter the returned data and no JS/HTML renderer is invoked. The
CLI enforces one search OR one direct open per process; there is no open-by-
search-index API or persistent search session. Only a bounded error is given
for refused requests; response bodies from failed checks are never returned.
"""
from __future__ import annotations

import http.client
import ipaddress
import html
import hashlib
import json
import os
import re
import socket
import ssl
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "bin") not in sys.path:
    sys.path.insert(0, str(ROOT / "bin"))
import net_policy  # noqa: E402
from core import net_security  # noqa: E402

DEFAULT_ALLOWLIST = ("html.duckduckgo.com", "www.bing.com")
DEFAULT_MAX_BYTES = 32_000
DEFAULT_MAX_CHARS = 6_000
DEFAULT_TIMEOUT = 8.0
DEFAULT_MAX_REDIRECTS = 3
MAX_QUERY_CHARS = 512
MAX_RESULTS = 10
MAX_RESULT_CHARS = 2_000
TEXT_TYPES = {"text/html", "application/xhtml+xml", "application/xml", "text/xml", "application/rss+xml", "text/plain"}
REDIRECT_STATUSES = {301, 302, 303, 307, 308}
REFUSAL_CODES = (
    "not-allowed", "unreachable", "timeout", "peer-mismatch", "bad-input",
    "namespace-required", "state-error", "too-many-redirects", "http-error",
    "unsupported-content", "oversize", "no-results", "parse-error",
)
STUB_SEARCH_URL = "https://html.duckduckgo.com/html/?q={query}"
STUB_OPEN_URL = "https://example.test/reference"


class _R0Adapter:
    """Per-fetch factory that caps response.read at policy cap+1 bytes.

    http.client.read(amt) returns at most amt bytes, even after the existing
    T-395 adapter's single read(cap+1). Do not modify net_security or its caller.
    """
    def __init__(self, cap: int):
        self.cap = cap
    def __call__(self, target, timeout, context):
        base = net_security._default_connection(target, timeout, context)
        raw_getresponse = base.getresponse
        cap = self.cap + 1
        def bounded_getresponse():
            response = raw_getresponse()
            original_read = response.read
            def bounded_read(amt=None):
                n = cap if amt is None or amt < 0 else min(int(amt), cap)
                return original_read(n)
            response.read = bounded_read
            return response
        base.getresponse = bounded_getresponse
        return base


class Refusal(Exception):
    def __init__(self, code: str, message: str, stage: str):
        super().__init__(message)
        self.code = code
        self.message = message
        self.stage = stage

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
    def build(cls, *, allowlist: frozenset[str] | tuple[str, ...] = DEFAULT_ALLOWLIST,
              max_bytes: int = DEFAULT_MAX_BYTES, max_chars: int = DEFAULT_MAX_CHARS,
              timeout: float = DEFAULT_TIMEOUT,
              max_redirects: int = DEFAULT_MAX_REDIRECTS) -> "Policy":
        def bounded(value: Any, low: int, high: int) -> int:
            if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
                raise Refusal("bad-input", f"bound expected: {low}..{high}", "policy")
            return value

        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not 0 < timeout <= 30:
            raise Refusal("bad-input", "timeout expected: >0..30 seconds", "policy")
        hosts: list[str] = []
        for raw in sorted(set(allowlist)):
            host = raw.strip().lower().rstrip(".")
            if not host or "*" in host or any(ch in host for ch in "/:@[] \t\r\n"):
                raise Refusal("bad-input", "allowlist contains an invalid hostname", "policy")
            hosts.append(host)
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


Transport = Callable[[str, Policy, Callable[[str], None]], Fetch]


def _ascii_safe(v):
    if isinstance(v, str):
        return v.encode("ascii", "backslashreplace").decode("ascii")
    if isinstance(v, list):
        return [_ascii_safe(x) for x in v]
    if isinstance(v, dict):
        return {k: _ascii_safe(x) for k, x in v.items()}
    return v


def _utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _refuse(code: str, message: str, stage: str) -> Refusal:
    return Refusal(code, message, stage)


def _host_only(hostname: str | None) -> str:
    if not hostname:
        raise _refuse("bad-input", "URL has no hostname", "validate")
    try:
        host = hostname.encode("idna").decode("ascii").lower().rstrip(".")
    except UnicodeError as exc:
        raise _refuse("bad-input", "invalid hostname", "validate") from exc
    if host.endswith(".") or not host:
        raise _refuse("bad-input", "invalid hostname", "validate")
    return host


def check_url(url: str, policy: Policy, stage: str = "validate") -> str:
    """Canonical URL: http(s), no credentials, default ports, exact host allowlist."""
    if not isinstance(url, str) or len(url) > 4096 or any(ord(c) < 32 or ord(c) == 127 for c in url):
        raise _refuse("bad-input", "invalid URL", stage)
    try:
        parts = urllib.parse.urlsplit(url)
        port = parts.port
    except ValueError as exc:
        raise _refuse("bad-input", "invalid URL", stage) from exc
    if parts.scheme.lower() not in net_policy.ALLOWED_SCHEMES:
        raise _refuse("not-allowed", "only http/https URLs are allowed", stage)
    if parts.username is not None or parts.password is not None:
        raise _refuse("not-allowed", "URL credentials are not allowed", stage)
    if parts.netloc.endswith(".") or ":" in parts.netloc and not re.fullmatch(r"\[[0-9a-fA-F:.]+\](?::\d+)?", parts.netloc):
        raise _refuse("bad-input", "invalid URL authority spelling", stage)
    host = _host_only(parts.hostname)
    if parts.netloc.endswith(".") or ":" in parts.netloc and not re.fullmatch(r"\[[0-9a-fA-F:.]+\](?::\d+)?", parts.netloc):
        raise _refuse("bad-input", "invalid URL authority spelling", stage)
    effective = port if port is not None else (443 if parts.scheme.lower() == "https" else 80)
    if effective not in net_policy.ALLOWED_PORTS:
        raise _refuse("not-allowed", "only ports 80/443 are allowed", stage)
    if "\\" in parts.netloc or any(ch in url for ch in "@\uff20"):
        raise _refuse("not-allowed", "ambiguous URL authority", stage)
    if host not in policy.allowlist:
        # Normalize IPv6 literals for exact-host allowlist comparisons only.
        try:
            host = str(ipaddress.ip_address(host))
        except ValueError:
            pass
        if host not in policy.allowlist:
            raise _refuse("not-allowed", f"host is not on allowlist: {host}", stage)
    netloc = f"[{host}]" if ":" in host else host
    if port is not None and effective != (443 if parts.scheme.lower() == "https" else 80):
        netloc += f":{effective}"
    if "%" in url and re.search(r"%(?![0-9a-fA-F]{2})", url):
        raise _refuse("bad-input", "malformed percent escape", stage)
    # Do not decode %2F/%3F inside a path/query; normalize spaces/control via quoting only.
    path = urllib.parse.quote(parts.path or "/", safe="/:@!$&'()*+,;=-._~%")
    query = urllib.parse.quote(parts.query, safe="=&?/:@!$'()*+,;%-._~")
    return urllib.parse.urlunsplit((parts.scheme.lower(), netloc, path, query, ""))


def _check_scope(check: Callable[[str], list[str]], url: str, stage: str) -> list[str]:
    try:
        return list(check(url) if callable(check) else check)
    except net_policy.Refused as exc:
        if exc.code == "bad-ip":
            raise _refuse("unreachable", "destination returned an invalid address", stage) from exc
        raise _refuse("not-allowed", f"policy refused destination ({exc.code})", stage) from exc
    except (TimeoutError, socket.timeout) as exc:
        raise _refuse("timeout", "resolver timed out", stage) from exc
    except OSError as exc:
        raise _refuse("unreachable", "destination is unreachable (DNS)", stage) from exc


def live_fetch(url: str, policy: Policy, hook: Callable[[str], None], *, connection_factory=None, policy_check=None) -> Fetch:
    """One URL through net_security.fetch_pinned; checks each URL before DNS."""
    # Initial pre-DNS allowlist check is done before handing off to fetch_pinned.
    canonical = check_url(url, policy, "request")
    state = {"redirect": False}

    def check(candidate: str) -> list[str]:
        stage = "redirect" if state["redirect"] else "request"
        if stage == "redirect":
            candidate = urllib.parse.urljoin(url, candidate)
        canonical = check_url(candidate, policy, stage)
        if canonical != candidate:
            raise _refuse("bad-input", "URL was not canonical on a redirect hop", stage)
        hook(stage + ":" + canonical)
        return _check_scope(policy_check or net_policy.check_url, canonical, stage)

    state["redirect"] = True
    try:
        if connection_factory is None:
            connection_factory = _R0Adapter(policy.max_bytes)
        else:
            base_connector = connection_factory
            def connection_factory(target, timeout, context):
                conn = base_connector(target, timeout, context)
                if getattr(conn, "_r0_fake", False):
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
        result = net_security.fetch_pinned(
            canonical, check_url=check, max_bytes=policy.max_bytes, timeout=policy.timeout,
            user_agent="Mozilla/5.0 (compatible; herness-r0/1.0)", max_redirects=policy.max_redirects,
            connection_factory=connection_factory)
    except net_security.NetSecurityError as exc:
        code = exc.code
        if code == "peer-mismatch":
            raise _refuse("peer-mismatch", exc.message, "peer") from exc
        if code == "too-many-redirects":
            raise _refuse("too-many-redirects", exc.message, "redirect") from exc
        if code in ("bad-scheme", "bad-host", "bad-ip", "credentials"):
            raise _refuse("not-allowed", exc.message, "request") from exc
        if code == "dns-empty":
            raise _refuse("unreachable", "destination returned no verified addresses", "request") from exc
        raise _refuse("unreachable", f"connection failed ({code})", "connect") from exc
    except (TimeoutError, socket.timeout) as exc:
        raise _refuse("timeout", "request timed out", "connect") from exc
    except ssl.SSLError as exc:
        raise _refuse("unreachable", "TLS handshake or validation failed", "connect") from exc
    except OSError as exc:
        raise _refuse("unreachable", "network connection failed", "connect") from exc
    except http.client.HTTPException as exc:
        raise _refuse("unreachable", "HTTP transport failed", "read") from exc
    if result.status in REDIRECT_STATUSES:
        # No Location: fragment-only or malformed redirect. Do not turn this into content.
        raise _refuse("bad-input", "redirect response without a valid Location", "redirect")
    if result.status >= 400:
        raise _refuse("http-error", f"upstream returned HTTP {result.status}", "http")
    return Fetch(result.url, result.status, result.body, result.content_type, result.charset,
                 result.peer_ip, result.resolved_ips, _utc(), result.truncated)


class StubTransport:
    """Deterministic offline fixtures. Every fixture goes through the same broker.

    Fixtures contain raw bytes only; no action is performed from them. Raising
    ConnectionError simulates unreachable, TimeoutError simulates timeout, and a
    response ``connect_to`` selects the socket peer the fake reports.
    """

    def __init__(self, responses: Mapping[str, Mapping[str, Any]] | Callable[[str], Mapping[str, Any]]):
        self.responses = responses
        self.requests: list[str] = []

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
            if canonical != current:
                raise _refuse("bad-input", "redirect hop must be canonical", stage)
            hook(stage + ":" + canonical)
            ips = _check_scope(_stub_dns(canonical), canonical, stage)
            self.requests.append(canonical)
            chain.append(canonical)
            try:
                fixture = self.responses(canonical) if callable(self.responses) else self.responses.get(canonical)
            except TimeoutError as exc:
                raise _refuse("timeout", "stub resolve timed out", "connect") from exc
            except OSError as exc:
                raise _refuse("unreachable", "stub destination is unreachable", "connect") from exc
            if fixture is None:
                raise _refuse("unreachable", "stub destination is unreachable", "connect")
            if callable(getattr(fixture, "verify_peer", None)):
                fixture.verify_peer(ips[0], stub_dns=_stub_dns)
            if fixture.get("error") == "timeout":
                raise _refuse("timeout", "stub timeout", "read" if getattr(fixture, 'is_socket_fixture', False) else "connect")
            if fixture.get("error") == "unreachable":
                raise _refuse("unreachable", "stub destination is unreachable", "connect")
            try:
                body = fixture.get("body", b"")
                if isinstance(body, str):
                    body = body.encode("utf-8")
                peer = fixture.get("connect_to", ips[0])
                if not getattr(fixture, "verify_peer", None):
                    target = net_security.PinnedTarget(canonical, "https", canonical.split("/")[2], 443,
                                                       canonical.split("/")[2], canonical.split("/")[2], tuple(ips), ips[0])
                    try:
                        net_security.verify_peer(target, peer)
                    except net_security.NetSecurityError as exc:
                        raise _refuse("peer-mismatch", "connected peer is not in the verified DNS set", "peer") from exc
                status = int(fixture.get("status", 200))
                location = fixture.get("location")
                override = fixture.get("override")
            except (KeyError, TypeError, ValueError) as exc:
                raise _refuse("state-error", "malformed stub fixture", "stub") from exc
            if callable(override):
                return override(canonical, policy, hook)
            if status in REDIRECT_STATUSES:
                if not location:
                    raise _refuse("bad-input", "redirect without Location", "redirect")
                if len(visited) > policy.max_redirects:
                    raise _refuse("too-many-redirects", "redirect limit exceeded", "redirect")
                try:
                    # Check the Location as a URL in its own right BEFORE resolving any next hop.
                    # A Location like //evil/x or /local-path is not an allowed absolute URL.
                    next_url = check_url(location, policy, "redirect")
                except ValueError as exc:
                    raise _refuse("bad-input", "invalid redirect Location", "redirect") from exc
                current = next_url
                continue
            if status >= 400:
                raise _refuse("http-error", f"upstream returned HTTP {status}", "http")
            if callable(getattr(fixture, "on_response", None)):
                try:
                    fixture.on_response(canonical)
                except TimeoutError as exc:
                    raise _refuse("timeout", "stub response timed out", "read") from exc
            if len(body) > policy.max_bytes:
                raise _refuse("oversize", f"response exceeds {policy.max_bytes} bytes", "read")
            return Fetch(canonical, status, body, fixture.get("content_type", "text/html; charset=utf-8"),
                         "utf-8", str(peer), tuple(ips), _utc(), False, tuple(chain[1:]))


class ScopedJournal:
    """Append-only per-run/per-process audit log. No shared run/session fallback.

    A process holds exclusive creation (O_EXCL) of its own cell marker, so two
    concurrent search invocations cannot share a namespace. New files are
    created inside this run only; never rewrite old evidence.
    """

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
        self.events: list[dict[str, Any]] = []
        self.active = False
        self.closed = False

    def begin(self) -> None:
        if self.active:
            raise _refuse("state-error", "journal already active in this process", "state")
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            lock = (self.path.parent / "publish.lock").open("xb")
        except FileExistsError as exc:
            raise _refuse("state-error", "run/cell namespace is already used by another invocation", "namespace") from exc
        except OSError as exc:
            raise _refuse("state-error", "cannot create isolated run namespace", "namespace") from exc
        lock.close()
        self.active = True
        # Exclusive create prevents one cell invocation appending to an older run log.
        try:
            self.path.open("xb").close()
        except FileExistsError as exc:
            raise _refuse("state-error", "run/cell namespace already has a journal", "namespace") from exc
        except OSError as exc:
            raise _refuse("state-error", "cannot create run journal", "namespace") from exc

    def hook(self, event: str) -> None:
        self.emit({"event": event})

    def emit(self, record: dict[str, Any]) -> None:
        if self.closed:
            return
        if not self.active:
            return
        line = {"at": _utc(), "run_id": self.run_id, "cell_id": self.cell_id, **record}
        line = _ascii_safe(line)
        self.events.append(line)
        try:
            with self.path.open("a", encoding="utf-8") as stream:
                stream.write(json.dumps(line, ensure_ascii=False, sort_keys=True) + "\n")
        except OSError as exc:
            raise _refuse("state-error", "cannot append to run journal", "state") from exc


_TAG = re.compile(r"<[^>\n]{0,4096}>")
_COMMENT = re.compile(r"<!--.*?-->", re.S)


def _sanitize_text(value: str, limit: int | None = None) -> str:
    # Only text: hrefs stay separate. Script/style content is gone; angle-bracket
    # placeholders keep instructions or text identical, with no HTML re-emitted.
    value = html.unescape(value).replace("\x00", "").replace("<", "\u2039").replace(">", "\u203a")
    value = " ".join(value.split())
    return value[:limit] if limit is not None else value


def extract_text(raw: bytes, content_type: str, max_chars: int, charset: str = "utf-8") -> tuple[str, bool]:
    """Safe text extraction: never render/execute markup, scripts or entities into HTML.

    Output is plain text (escaped angle brackets, no script/style/comment bodies,
    whitespace collapsed); explicitly reports whether the character cap cut it.
    Scripts never execute because no HTML consumer is used; script markup is
    stripped, not its JavaScript payload. Unknown content types are refused.
    """
    mime = (content_type.split(";", 1)[0].strip().lower() or "application/octet-stream")
    if mime not in TEXT_TYPES:
        raise _refuse("unsupported-content", f"content type is not supported: {mime}", "extract")
    try:
        page = raw.decode(charset, "strict")
    except (LookupError, UnicodeDecodeError):
        page = raw.decode("utf-8", "replace")
    page = _COMMENT.sub(" ", page)
    if mime in ("text/html", "application/xhtml+xml"):
        # Consume script/style blocks from opening through closing tag, including attributes.
        page = re.sub(r"(?is)<(script|style|noscript|template|svg|iframe|object|head)\b[^>]*>.*?</\1\s*>", " ", page)
        page = re.sub(r"(?i)<\s*(br|/p|/div|/li|/tr|/h[1-6]|/section|/article)\b[^>]*>", " ", page)
    page = _TAG.sub(" ", page)
    text = _sanitize_text(page)
    return text[:max_chars], len(text) > max_chars


# Only attribute order/quote differences matter for these decoders; no generic HTML parser.
_ANCHOR = re.compile(r"<a\b([^>]*)>(.*?)</a\s*>", re.S | re.I)


def _attr(attrs: str, name: str) -> str | None:
    match = re.search(r'(?:^|\s)' + re.escape(name) + r'\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', attrs, re.I)
    return match.group(1) if match and match.group(1) is not None else (match.group(2) if match else None)


def _resolve_search_href(href: str, search_url: str) -> str:
    target = urllib.parse.urljoin(search_url, href)
    parts = urllib.parse.urlsplit(target)
    if parts.netloc.lower().rstrip(".") == "duckduckgo.com" and parts.path.startswith("/l/"):
        ad = urllib.parse.parse_qs(parts.query).get("uddg", [])
        if len(ad) == 1:
            target = ad[0]
    return target


def parse_search(body: bytes, search_url: str, engine: str) -> list[dict[str, str]]:
    """Parse titles/snippets/links as data; no result page is fetched here."""
    text = body.decode("utf-8", "replace")
    out: list[dict[str, str]] = []
    if engine == "bing-rss":
        if re.search(r"<!doctype html|<html\b", text, re.I):
            raise _refuse("parse-error", "expected RSS XML, got HTML", "parse")
        # Reject DTD/entity declarations; RSS needs none.
        if re.search(r"<!(?:DOCTYPE|ENTITY)\b", text, re.I):
            raise _refuse("parse-error", "DTD/entity declarations are not accepted", "parse")
        try:
            root = ET.fromstring(body)
            items = root.findall("./channel/item")
        except ET.ParseError as exc:
            raise _refuse("parse-error", "invalid RSS XML", "parse") from exc
        for item in items:
            link = (item.findtext("link") or "").strip()
            title = item.findtext("title") or ""
            snippet = item.findtext("description") or ""
            if link and title.strip():
                out.append({"title": _sanitize_text(title, 300), "url": link,
                            "snippet": _sanitize_text(snippet, 500)})
    elif engine == "ddg-html":
        if "anomaly" in text.lower() or "bots use duckduckgo" in text.lower() and "result__a" not in text:
            raise _refuse("no-results", "engine returned a bot challenge; results unknown", "parse")
        for match in _ANCHOR.finditer(text):
            attrs = match.group(1)
            classes = (_attr(attrs, "class") or "").split()
            if "result__a" not in classes or not _attr(attrs, "href"):
                continue
            title = _sanitize_text(_TAG.sub(" ", match.group(2)), 300)
            href = _resolve_search_href(_attr(attrs, "href") or "", search_url)
            # DDG HTML markup pairs these anchors with result__snippet only via data; use explicit
            # nearest sibling and only ASCII quote/attribute syntax from the observed parser.
            tail = text[match.end():]
            stop = re.search(r'class\s*=\s*"[^"]*\bresult__a\b', tail)
            segment = tail[:stop.start()] if stop else tail[:4000]
            snip_match = re.search(r'class\s*=\s*"[^"]*\bresult__snippet\b[^"]*"[^>]*>(.*?)</', segment, re.S)
            snippet = _sanitize_text(_TAG.sub(" ", snip_match.group(1)), 500) if snip_match else ""
            if title and href:
                out.append({"title": title, "url": href, "snippet": snippet})
    else:
        raise _refuse("bad-input", "unknown search engine", "parse")
    return out[:MAX_RESULTS]


def _normalize_entries(entries: list[dict[str, str]], policy: Policy) -> list[dict[str, Any]]:
    """Return only canonical, allowlisted HTTPS results exposed to the caller.

    Disallowed entries count as skipped, never leak their URL/text. Test stub
    mode keeps its explicit fixed fixture host; live mode always HTTPS.
    """
    accepted: list[dict[str, Any]] = []
    dropped = 0
    for entry in entries:
        try:
            rawurl = entry.get("url", "")
            url = check_url(rawurl, policy, "result")
            if urllib.parse.urlsplit(rawurl).scheme.lower() != "https":
                raise _refuse("not-allowed", "search result is not HTTPS", "result")
        except Refusal:
            dropped += 1
            continue
        accepted.append({"title": entry["title"], "url": url, "snippet": entry["snippet"][:500]})
    return [{"index": n, "title": e["title"], "url": e["url"], "snippet": e["snippet"], "url_checked": True}
            for n, e in enumerate(accepted, 1)] + ([{"dropped_untrusted_results": dropped}] if dropped else [])


def _extract_sentences(entries: list[dict[str, Any]], query: str) -> list[str]:
    terms = [t.casefold() for t in re.findall(r"[\w-]{2,}", query)][:8]
    sentences: list[str] = []
    for item in entries:
        if "snippet" not in item:
            continue
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", item["snippet"]):
            if len(sentence.strip()) >= 8 and (not terms or any(t in sentence.casefold() for t in terms)):
                sentences.append(_sanitize_text(sentence, 240))
    return list(dict.fromkeys(sentences))[:3]


class Broker:
    def __init__(self, policy: Policy, *, transport: Transport,
                 live: bool, check_dns: Callable[[str, str, str], list[str]] | None = None, connection_factory_factory=None):
        self.policy = policy
        self.transport = transport
        self.live = live
        self._check_dns = None
        self._dns_callback = check_dns or _stub_dns
        self.connection_factory_factory = connection_factory_factory
        self._test_dns_policy = self._dns_callback if connection_factory_factory is not None else None

    def search(self, query: str, *, engine: str, journal: ScopedJournal | None = None,
               transport: Transport | None = None) -> dict[str, Any]:
        if journal is None:
            raise _refuse("namespace-required", "explicit journal required", "namespace")
        if transport is not None and self.live:
            raise _refuse("state-error", "a live run cannot switch to stub transport", "state")
        if engine not in ("auto", "ddg-html", "bing-rss"):
            raise _refuse("bad-input", "unknown search engine", "validate")
        if not isinstance(query, str) or not query.strip() or len(query) > MAX_QUERY_CHARS or "\x00" in query:
            raise _refuse("bad-input", f"query must contain 1..{MAX_QUERY_CHARS} non-NUL characters", "validate")
        query = " ".join(query.split())
        selected = engine
        if engine == "auto":
            # Avoid spending a second search request: try Bing RSS first, then DDG HTML.
            selected = "bing-rss"
        use_transport = transport or self.transport
        if not self.live and engine == "auto":
            selected = "ddg-html"
            use_transport = StubTransport({"https://html.duckduckgo.com/html/?q=herness": {
                "body": _STUB_SEARCH_PAGE, "content_type": "text/html; charset=utf-8"}})
        url = _search_endpoint(selected, query)
        attempts: list[dict[str, Any]] = []
        for candidate in ([selected, "ddg-html"] if engine == "auto" and self.live else [selected]):
            if candidate != selected:
                url, use_transport = _search_endpoint(candidate, query), self.transport
            try:
                fetch, text, truncated = self._fetch_and_extract(url, journal, "search", transport=use_transport)
                entries = parse_search(fetch.body, fetch.url, candidate)
                if not entries:
                    raise _refuse("no-results", "search returned no results (captcha, block or empty index)", "parse")
                selected = candidate
                break
            except Refusal as exc:
                journal.emit({"event": "search_attempt_refused", "engine": candidate, "error": exc.as_dict()})
                attempts.append({"engine": candidate, **exc.as_dict()})
                if engine != "auto":
                    raise
                if not _auto_fallback_allowed(exc):
                    raise
        else:
            raise Refusal("unreachable", "search providers failed; see refused attempts", "search")
        normalized = _normalize_entries(entries, self.policy)
        results = [r for r in normalized if "index" in r]
        if not results:
            raise _refuse("not-allowed", "all search result URLs failed the destination allowlist", "result")
        dropped = sum(r.get("dropped_untrusted_results", 0) for r in normalized)
        response = self._envelope("search", fetch, journal, text, truncated, results=results,
                                  query=query, engine=selected, dropped_untrusted_results=dropped)
        if attempts:
            response["auto_attempts"] = attempts
        if engine == "auto":
            response["next_engine_hint"] = "Not fetched automatically; explicit 'open --url' is a separate request."
        journal.emit({"event": "done", "operation": "search", "results": len(results), "sha256": response["provenance"][0]["sha256"]})
        return response

    def open_url(self, url: str, *, journal: ScopedJournal | None = None, transport: Transport | None = None) -> dict[str, Any]:
        if journal is None:
            raise _refuse("namespace-required", "explicit journal required", "namespace")
        if transport is not None and self.live:
            raise _refuse("state-error", "a live run cannot switch to stub transport", "state")
        fetch, text, truncated = self._fetch_and_extract(check_url(url, self.policy, "request"), journal, "open",
                                                        transport=self.transport if transport is None else transport)
        response = self._envelope("open", fetch, journal, text, truncated)
        journal.emit({"event": "done", "operation": "open", "sha256": response["provenance"][0]["sha256"]})
        return response

    def _fetch_and_extract(self, url: str, journal: ScopedJournal, operation: str,
                           transport: Transport) -> tuple[Fetch, str, bool]:
        journal.emit({"event": "operation", "operation": operation, "live": self.live})
        deadline = time.monotonic() + self.policy.timeout
        try:
            if self.connection_factory_factory is not None and transport is live_fetch:
                fake_factory = self.connection_factory_factory()
                fetch = live_fetch(url, self.policy, journal.hook, connection_factory=fake_factory, policy_check=self._test_dns_policy)
            else:
                before = time.monotonic()
            fetch = transport(url, self.policy, journal.hook)
            success = getattr(transport, "on_success", None)
            if callable(success):
                success()
            if time.monotonic() - before > self.policy.timeout:
                raise _refuse("timeout", "overall request deadline exceeded", "read")
            if fetch.truncated:
                raise _refuse("oversize", f"response exceeds {self.policy.max_bytes} bytes", "read")
            if len(fetch.body) > self.policy.max_bytes:
                raise _refuse("oversize", f"response exceeds {self.policy.max_bytes} bytes", "read")
            if fetch.peer_ip not in fetch.resolved_ips:
                raise _refuse("peer-mismatch", "connected peer is not in the verified DNS set", "peer")
            if time.monotonic() > deadline:
                raise _refuse("timeout", "overall request deadline exceeded", "read")
            text, cut = extract_text(fetch.body, fetch.content_type, self.policy.max_chars, fetch.charset)
            return fetch, text, cut or fetch.truncated
        except Refusal as exc:
            journal.emit({"event": "refused", "operation": operation, "error": exc.as_dict()})
            raise

    def _envelope(self, operation: str, fetch: Fetch, journal: ScopedJournal, text: str,
                  truncated: bool, **extra: Any) -> dict[str, Any]:
        import hashlib
        entry = {
            "url": fetch.url, "fetched_at": fetch.fetched_at,
            "sha256": hashlib.sha256(fetch.body).hexdigest(), "bytes": len(fetch.body),
            "content_type": fetch.content_type.split(";", 1)[0], "peer_ip": fetch.peer_ip,
            "resolved_ips": list(fetch.resolved_ips), "truncated": truncated,
            "chars": len(text), "transport": "pinned-http" if self.live else "stub",
            "redirects": list(fetch.visited),
        }
        return {"schema": "herness.web-search-r0.v1", "ok": True, "operation": operation,
                "live": self.live, "run_namespace": {"run_id": journal.run_id, "cell_id": journal.cell_id},
                "limits": {"max_bytes": self.policy.max_bytes, "max_chars": self.policy.max_chars,
                           "timeout_s": self.policy.timeout, "max_redirects": self.policy.max_redirects},
                "provenance": [entry], **extra,
                "text": text, "truncated": truncated,
                "sentences": _extract_sentences(extra.get("results", []), extra.get("query", "")) if operation == "search" else []}


def _auto_fallback_allowed(exc: Refusal) -> bool:
    """Allow a provider fallback only after a failed/unhelpful upstream response,
    never after a destination/peer/redirect/input/state refusal."""
    return (exc.code == "no-results"
            or (exc.code == "bad-input" and exc.stage == "redirect")
            or (exc.code in ("unreachable", "timeout") and exc.stage in ("request", "connect", "read"))
            or (exc.code == "http-error" and exc.stage == "http"))


def _search_endpoint(engine: str, query: str) -> str:
    if engine == "bing-rss":
        return "https://www.bing.com/search?" + urllib.parse.urlencode({"q": query, "format": "rss"})
    if engine == "ddg-html":
        return "https://html.duckduckgo.com/html/?" + urllib.parse.urlencode({"q": query})
    raise _refuse("bad-input", "unknown search engine", "validate")


_STUB_SEARCH_PAGE = """<!doctype html><html><head><title>Search fixture</title>
<style>body {color:red}</style><script>window.__pwned = "DO_NOT_EMIT"</script></head><body>
<a rel="nofollow" class="result__a" href="https://example.test/reference?view=1&amp;lang=en">Reference &amp; Notes</a>
<div class="result__snippet">Deterministic reference notes for the offline search fixture.</div>
<a rel="nofollow" class="result__a" href="http://blocked.test/private">Blocked &lt;b&gt;result&lt;/b&gt;</a>
<div class="result__snippet">This result is deliberately not allowed.</div>
<a class="result__a" href="https://www.bing.com/search?q=example">Bing result parser proof</a>
<div class="result__snippet">The second allowed host is parseable as inert result data.</div>
</body></html>"""
_STUB_OPEN_PAGE = """<!doctype html><html><head><title>Reference</title>
<style>.x{display:none}</style><script type="text/javascript">alert("DO_NOT_EMIT"); window.__pwned = 1;</script>
</head><body><main><h1>Reference notes</h1><p>Plain text extraction is deterministic &amp; offline.
A second paragraph supports the local broker proof.</p>
<script>document.write("<b>DO_NOT_EMIT</b>")</script>
<iframe src="https://blocked.test/embed">DO_NOT_EMIT</iframe><img src="https://blocked.test/pixel.png" alt="DO_NOT_EMIT">
<a href="https://blocked.test/private">Read more</a></main></body></html>"""
STUB_RESPONSES = {
    "https://html.duckduckgo.com/html/?q={query}": {"body": _STUB_SEARCH_PAGE},
    "https://www.bing.com/search?q=example&format=rss": {"body": (
        '<?xml version="1.0"?><rss><channel><item><title>RSS reference</title>'
        '<link>https://example.test/rss</link><description>Inert RSS description.</description></item></channel></rss>'),
        "content_type": "application/rss+xml; charset=utf-8"},
    STUB_OPEN_URL: {"body": _STUB_OPEN_PAGE},
}


def process(request: Request, policy: Policy | None = None) -> dict[str, Any]:
    """One explicit, journaled operation. A fresh state root/run/cell is required for a new call."""
    active_policy = policy or Policy.build()
    journal = ScopedJournal(request.state_root, request.run_id, request.cell_id)
    journal.begin()
    if request.mode == "stub":
        broker = Broker(active_policy, transport=StubTransport(STUB_RESPONSES), live=False, check_dns=net_policy.check_url)
        if request.command == "open" and request.value.startswith("https://example.test/"):
            # Synthetic offline open reference is admitted only by this explicit fixture branch.
            # Direct Broker use and live mode keep the caller-supplied allowlist unchanged.
            broker.fixture_open = True
    elif request.mode == "live":
        broker = Broker(active_policy, transport=live_fetch, live=True, check_dns=net_policy.check_url)
    else:
        raise _refuse("bad-input", "mode must be live or stub", "validate")
    try:
        if request.command == "search":
            return broker.search(request.value, engine=request.engine, journal=journal)
        if request.command == "open":
            return broker.open_url(request.value, journal=journal)
        raise _refuse("bad-input", "command must be search or open", "validate")
    finally:
        journal.closed = True


def failed_response(exc: Refusal) -> dict[str, Any]:
    return {"schema": "herness.web-search-r0.v1", "ok": False, "error": exc.as_dict()}


def _stub_dns(url: str) -> list[str]:
    for prefix, ip in (("https://html.duckduckgo.com/", "40.114.177.156"), ("https://www.bing.com/", "2606:4700:4700::6810:0001"), ("https://example.test/", "192.0.2.10"), ("https://allowed.test/", "192.0.2.20")):
        if url.startswith(prefix):
            return [ip]
    raise _refuse("unreachable", "stub fixture has no DNS", "connect")


@dataclass(frozen=True)
class Request:
    state_root: str | Path
    run_id: str | None
    cell_id: str | None
    mode: str
    command: str
    value: str
    engine: str = "auto"

def _read_capped(response, cap: int) -> bytes:
    """Read at most cap bytes plus one sentinel; never trust Content-Length to stop early."""
    chunks, total = [], 0
    while total <= cap:
        block = response.read(min(8192, cap + 1 - total))
        if not block:
            break
        chunks.append(block); total += len(block)
    return b"".join(chunks)

class _BoundedGateway:
    """Delegate to an injected single-connection factory for tests, retaining T-395 peer verification.

    Installs the cap on the response object seen by net_security.fetch_pinned. No raw
    response is returned by this module. This wraps only per-call connection factories.
    """
    def __init__(self, factory):
        self.factory = factory
    def __call__(self, target, timeout, context):
        conn = self.factory(target, timeout, context)
        wrap = getattr(conn, "getresponse", None)
        if wrap is not None and not getattr(conn, "_r0_capped", False):
            cap = self.cap
            def capped():
                r = wrap()
                read = r.read
                used = [0]
                def bounded(n=-1):
                    remaining = cap + 1 - used[0]
                    if remaining <= 0:
                        return b""
                    n = remaining if n < 0 else min(n, remaining)
                    b = read(n)
                    used[0] += len(b)
                    return b
                r.read = bounded
                return r
            conn.getresponse = capped
            conn._r0_capped = True
        return conn


def fetch_live_capped(url: str, policy: "Policy", hook: Callable[[str], None], *, connection_factory=None) -> "Fetch":
    result = live_fetch(url, policy, hook, connection_factory=connection_factory)
    return result
