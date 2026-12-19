"""T-395: pre-activation network security contracts (N-01..N-04).

Pure/policy helpers only.  Importing this module does not open a socket,
start a browser, copy a profile or activate any network capability.
"""
from __future__ import annotations

import http.client
import ipaddress
import os
import re
import socket
import ssl
import tempfile
import urllib.parse
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable

MAX_FETCH_BYTES = 1_000_000
DEFAULT_FETCH_BYTES = 200_000
MAX_REDIRECTS = 5
CDP_OPT_IN_ENV = "HERNESS_BROWSER_ALLOW_CDP"
ISOLATED_PROFILE_ENV = "HERNESS_BROWSER_ISOLATED_PROFILE"
NAMESPACE_ID_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")


class NetSecurityError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def clamp_max_bytes(value: Any, *, default: int = DEFAULT_FETCH_BYTES) -> int:
    """F-22: no caller can request an unbounded response."""
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = default
    if isinstance(value, bool) or number <= 0:
        number = default
    return max(1, min(number, MAX_FETCH_BYTES))


def _norm_ip(value: str) -> str:
    try:
        return str(ipaddress.ip_address(str(value).strip("[]")))
    except ValueError as error:
        raise NetSecurityError("bad-ip", f"not a peer IP: {value!r}") from error


def _host_header(host: str, port: int, scheme: str) -> str:
    host_part = f"[{host}]" if ":" in host else host
    default = 443 if scheme == "https" else 80
    return host_part if port == default else f"{host_part}:{port}"


@dataclass(frozen=True)
class PinnedTarget:
    url: str
    scheme: str
    host: str
    port: int
    host_header: str
    sni_host: str
    resolved_ips: tuple[str, ...]
    pinned_ip: str


def plan_pinned_target(url: str, check_url: Callable[[str], Iterable[str]]) -> PinnedTarget:
    """N-01 resolve -> verify all IPs -> choose an already-verified IP.

    check_url is the existing policy gate (net_policy.check_url for net.py);
    it must return the verified IP list.  No second DNS lookup is done here.
    """
    parsed = urllib.parse.urlsplit(url)
    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https"):
        raise NetSecurityError("bad-scheme", "only http/https")
    host = parsed.hostname
    if not host:
        raise NetSecurityError("bad-host", "URL has no hostname")
    try:
        host = host.encode("idna").decode("ascii")
    except UnicodeError:
        pass
    port = parsed.port or (443 if scheme == "https" else 80)
    try:
        raw_ips = list(check_url(url) or [])
    except Exception:
        raise
    seen: list[str] = []
    for raw in raw_ips:
        ip = _norm_ip(raw)
        if ip not in seen:
            seen.append(ip)
    if not seen:
        raise NetSecurityError("dns-empty", f"{host}: policy returned no verified IP")
    return PinnedTarget(
        url=url, scheme=scheme, host=host, port=int(port),
        host_header=_host_header(host, int(port), scheme),
        sni_host=host, resolved_ips=tuple(seen), pinned_ip=seen[0],
    )


def verify_peer(target: PinnedTarget, peer_ip: str) -> str:
    """N-01: actual socket peer must be one of the verified pin set."""
    actual = _norm_ip(peer_ip)
    if actual not in target.resolved_ips:
        raise NetSecurityError(
            "peer-mismatch",
            f"connected peer {actual} is not a verified IP for {target.host}",
        )
    return actual


class PinnedHTTPConnection(http.client.HTTPConnection):
    def __init__(self, target: PinnedTarget, timeout: float = 20.0):
        super().__init__(target.host, target.port, timeout=timeout)
        self._target = target

    def connect(self) -> None:
        sock = socket.create_connection((self._target.pinned_ip, self._target.port), self.timeout)
        try:
            peer = sock.getpeername()[0]
            verify_peer(self._target, peer)
        except BaseException:
            sock.close()
            raise
        self.sock = sock


class PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, target: PinnedTarget, timeout: float = 20.0,
                 context: ssl.SSLContext | None = None):
        super().__init__(target.host, target.port, timeout=timeout,
                         context=context or ssl.create_default_context())
        self._target = target

    def connect(self) -> None:
        raw = socket.create_connection((self._target.pinned_ip, self._target.port), self.timeout)
        try:
            sock = self._context.wrap_socket(raw, server_hostname=self._target.sni_host)
        except BaseException:
            raw.close()
            raise
        try:
            sock.settimeout(self.timeout)
            verify_peer(self._target, sock.getpeername()[0])
        except BaseException:
            sock.close()
            raise
        self.sock = sock


@dataclass
class PinnedFetchResult:
    url: str
    status: int
    text: str
    body: bytes
    bytes_read: int
    truncated: bool
    charset: str
    content_type: str
    peer_ip: str
    resolved_ips: tuple[str, ...]
    host_header: str


def _default_connection(target: PinnedTarget, timeout: float,
                        context: ssl.SSLContext) -> http.client.HTTPConnection:
    if target.scheme == "https":
        return PinnedHTTPSConnection(target, timeout, context)
    return PinnedHTTPConnection(target, timeout)


def fetch_pinned(
    url: str,
    *,
    check_url: Callable[[str], Iterable[str]],
    max_bytes: int = DEFAULT_FETCH_BYTES,
    timeout: float = 20.0,
    form: dict[str, str] | None = None,
    user_agent: str = "herness/1.0",
    connection_factory: Callable[[PinnedTarget, float, ssl.SSLContext], Any] | None = None,
    ssl_context: ssl.SSLContext | None = None,
    max_redirects: int = MAX_REDIRECTS,
) -> PinnedFetchResult:
    """N-01 pinned HTTP fetch: check -> pinned connect -> verify peer per hop.

    Redirects are followed manually; every Location is normalized and sent
    through check_url again, then connected to its newly verified pin.
    Tests inject check_url and connection_factory (no live network).
    """
    cap = clamp_max_bytes(max_bytes)
    context = ssl_context or ssl.create_default_context()
    factory = connection_factory or _default_connection
    current = url
    method = "POST" if form else "GET"
    data = urllib.parse.urlencode(form).encode("utf-8") if form else None
    visited = 0
    while True:
        target = plan_pinned_target(current, check_url)
        conn = factory(target, float(timeout), context)
        try:
            parsed = urllib.parse.urlsplit(current)
            path = parsed.path or "/"
            if parsed.query:
                path += "?" + parsed.query
            headers = {
                "Host": target.host_header,
                "User-Agent": user_agent,
                "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
            }
            if form:
                headers["Content-Type"] = "application/x-www-form-urlencoded"
            conn.request(method, path, body=data, headers=headers)
            response = conn.getresponse()
            sock_obj = getattr(conn, "sock", None)
            if sock_obj is not None and hasattr(sock_obj, "getpeername"):
                verified_peer = _norm_ip(sock_obj.getpeername()[0])
            elif getattr(conn, "peer_ip", None) is not None:
                verified_peer = _norm_ip(conn.peer_ip)
            else:
                verified_peer = None
            if verified_peer is not None:
                verify_peer(target, verified_peer)
            status = int(response.status)
            location = response.getheader("Location") if hasattr(response, "getheader") else None
            if status in (301, 302, 303, 307, 308) and location:
                visited += 1
                if visited > max_redirects:
                    raise NetSecurityError("too-many-redirects", "redirect limit exceeded")
                current = urllib.parse.urljoin(current, location)
                if status == 303:
                    method, data, form = "GET", None, None
                continue
            raw = response.read(cap + 1)
            content_type = response.getheader("Content-Type") or ""
            charset = "utf-8"
            match = re.search(r"charset=([\w-]+)", content_type)
            if match:
                charset = match.group(1).lower()
            truncated = len(raw) > cap
            raw = raw[:cap]
            try:
                text = raw.decode(charset, "replace")
            except LookupError:
                charset = "utf-8"
                text = raw.decode(charset, "replace")
            sock_obj = getattr(conn, "sock", None)
            if sock_obj is not None and hasattr(sock_obj, "getpeername"):
                peer_ip = _norm_ip(sock_obj.getpeername()[0])
            elif hasattr(conn, "peer_ip"):
                peer_ip = _norm_ip(conn.peer_ip)
            else:
                peer_ip = target.pinned_ip
            peer = verify_peer(target, peer_ip)
            return PinnedFetchResult(
                url=current, status=status, text=text, body=raw,
                bytes_read=len(raw), truncated=truncated, charset=charset,
                content_type=content_type, peer_ip=peer,
                resolved_ips=target.resolved_ips, host_header=target.host_header,
            )
        finally:
            close = getattr(conn, "close", None)
            if close:
                try:
                    close()
                except Exception:
                    pass


# N-02: explicit run/cell session namespace.  No fallback shared session file.
def validate_namespace_id(value: Any, *, name: str) -> str:
    text = str(value or "").strip()
    if not text or text in (".", "..") or not NAMESPACE_ID_RE.fullmatch(text):
        raise NetSecurityError("namespace-id", f"{name}: invalid namespace id")
    return text


def session_namespace(state_root: str | Path, run_id: str, cell_id: str) -> dict[str, Any]:
    """Return isolated paths for one run/cell; missing/invalid ids fail closed."""
    run_id = validate_namespace_id(run_id, name="run_id")
    cell_id = validate_namespace_id(cell_id, name="cell_id")
    root = Path(state_root) / "sessions" / run_id / cell_id
    return {
        "run_id": run_id,
        "cell_id": cell_id,
        "scope": f"{run_id}/{cell_id}",
        "root": root,
        "session": root / "session.json",
        "journal": root / "net.jsonl",
    }


def resolve_namespace_identity(run_id: str | None = None, cell_id: str | None = None,
                               environ: dict[str, str] | None = None) -> tuple[str, str]:
    env = os.environ if environ is None else environ
    run = run_id or env.get("HERNESS_RUN_ID")
    cell = cell_id or env.get("HERNESS_CELL_ID")
    if not run or not cell:
        raise NetSecurityError(
            "namespace-required",
            "explicit run_id/cell_id required; shared runs/net session is forbidden",
        )
    return validate_namespace_id(run, name="run_id"), validate_namespace_id(cell, name="cell_id")


# N-03: browser CDP is explicit opt-in and gets a fresh isolated temp profile.
def browser_cdp_enabled(environ: dict[str, str] | None = None) -> bool:
    env = os.environ if environ is None else environ
    return env.get(CDP_OPT_IN_ENV) == "1"


def _personal_chrome_profile() -> Path:
    return Path.home() / "AppData/Local/Google/Chrome/User Data"


def validate_isolated_profile(path: str | Path, *, temp_root: str | Path | None = None,
                              require_empty: bool = True) -> Path:
    candidate = Path(path).expanduser().resolve()
    base = Path(temp_root).expanduser().resolve() if temp_root else Path(tempfile.gettempdir()).resolve()
    personal = _personal_chrome_profile().resolve()
    fixed = Path(r"C:\111\chrome-cdp").resolve()
    try:
        candidate.relative_to(personal)
        raise NetSecurityError("profile-not-isolated", "personal Chrome profile path refused")
    except ValueError:
        pass
    if candidate == fixed or candidate == personal:
        raise NetSecurityError("profile-not-isolated", "shared chrome-cdp/personal profile refused")
    try:
        candidate.relative_to(base)
    except ValueError as error:
        raise NetSecurityError("profile-not-isolated", "profile must be under the temp root") from error
    if not candidate.name.lower().startswith("herness-browser-"):
        raise NetSecurityError("profile-not-isolated", "profile name must be herness-browser-*")
    if require_empty and candidate.exists() and any(candidate.iterdir()):
        raise NetSecurityError("profile-not-isolated", "isolated temp profile must be fresh/empty")
    return candidate


def create_isolated_profile(temp_root: str | Path | None = None) -> Path:
    base = Path(temp_root) if temp_root else None
    if base is not None:
        base.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix="herness-browser-", dir=str(base) if base else None))


def cleanup_isolated_profile(path: str | Path, *, temp_root: str | Path | None = None) -> bool:
    candidate = validate_isolated_profile(path, temp_root=temp_root, require_empty=False)
    if candidate.exists():
        import shutil
        shutil.rmtree(candidate)
    return not candidate.exists()


# N-04: explicit enforcement matrix. webfetch/browser are host-only surfaces;
# room core-rs KNOWN_TOOLS has neither (test asserts unreachable).
HTTP_PATH_MATRIX: tuple[dict[str, Any], ...] = (
    {
        "path": "bin/net.py",
        "surface": "room_network",
        "room_reachable": True,
        "enforcement": ["net_policy.check_url", "net_security.fetch_pinned"],
        "notes": "pinned IP + original Host/SNI + peer verify + redirect recheck",
    },
    {
        "path": "core/webfetch.py",
        "surface": "host_only",
        "room_reachable": False,
        "enforcement": ["not in core-rs KNOWN_TOOLS", "max_bytes clamp MAX_FETCH_BYTES"],
        "notes": "host CLI/tool surface only; must not be exposed by room agent",
    },
    {
        "path": "core/browser_search.py",
        "surface": "host_only_owner_cdp",
        "room_reachable": False,
        "enforcement": [CDP_OPT_IN_ENV, "isolated temp profile only"],
        "notes": "no personal browser profile copy; explicit owner opt-in",
    },
)


def http_policy_matrix() -> list[dict[str, Any]]:
    return [dict(row, enforcement=list(row["enforcement"])) for row in HTTP_PATH_MATRIX]
