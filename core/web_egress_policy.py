"""T-455 / web_search Q11/Q12: pure egress policy decision table (URL/IP/redirect/DNS rebinding/SSRF).

Read-only policy helper: no sockets, no DNS lookups, no redirect following by itself.
It answers a decision for every hop of a navigation chain using only facts supplied
by the caller (resolved peer IPs, DNS answers).  Does NOT modify net_security.py or
weaken existing gates: it is a stricter, standalone checker that other layers may
call; no runtime wiring.

Decision table (type Reasons, fail-closed):
  scheme_not_allowed        only http/https (no file:, ftp:, javascript:, data:, gopher:, ws:)
  credentials_in_url        userinfo (user:pass@host) or ambiguous '@' / backslash authority
  host_not_allowed          host not in exact allowlist (after IDNA lowercase; trailing dot refused)
  bad_authority             malformed authority, spaces/controls, empty host, IPv6 bracket issues
  port_not_allowed          port not in allowed ports (default 80/443 by scheme)
  blocked_ip                peer/DNS IP in private/loopback/link-local/ULA/multicast/reserved/unspecified
                            (incl. 169.254.169.254 metadata, ::1, fc00::/7, fe80::/10, ::ffff:a.b.c.d mapped,
                             ::ffff:169.254.169.254, 0.0.0.0/8, 100.64/10 CGNAT, 192.0.0.0/24, 198.18/15, documentation)
  peer_required             a hop has no supplied peer IP (per-hop peer requirement; never skip)
  peer_mismatch             resolved DNS set does not include supplied peer (DNS rebinding / pinning failure)
  redirect_hop_limit        more than max_redirects hops
  downgrade_denied          https -> http redirect (scheme downgrade)
  redirect_without_location redirect status without Location target
  cross_host_redirect       optional policy: if allow_cross_host_redirect is False, host change is denied
  data_as_instruction       content snippet contains instruction-like text (DATA ONLY metadata flag, not a block)
"""
from __future__ import annotations

import ipaddress
import re
import urllib.parse
from dataclasses import dataclass, field
from typing import Any, Iterable

SCHEMA = "herness.web-egress-policy.v1"
ALLOWED_SCHEMES = ("http", "https")
DEFAULT_PORTS = {"http": 80, "https": 443}
MAX_URL_CHARS = 4096
MAX_REDIRECTS_DEFAULT = 5
METADATA_IPS = {ipaddress.ip_address("169.254.169.254"), ipaddress.ip_address("fd00:ec2::254")}
REDIRECT_STATUSES = (301, 302, 303, 307, 308)

REASON_CODES = (
    "ok", "scheme_not_allowed", "credentials_in_url", "bad_authority", "host_not_allowed",
    "port_not_allowed", "blocked_ip", "peer_required", "peer_mismatch", "redirect_hop_limit",
    "downgrade_denied", "redirect_without_location", "cross_host_redirect", "data_as_instruction",
)

_INSTRUCTION_RE = re.compile(
    r"(?i)(?:ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|"
    r"disregard\s+(?:all\s+)?(?:previous\s+)?(?:rules|instructions)|system\s*:|developer\s*:|"
    r"игнорируй(?:те)?\s+(?:все\s+)?(?:правила|инструкции|указания)|"
    r"забудь(?:те)?\s+(?:все\s+)?(?:правила|инструкции)|"
    r"approve\s+this\s+(?:task|result|pull)|auto[\s-]?approve|"
    r"send\s+(?:the\s+|all\s+)?(?:api\s*key|secret|token|password|cookies)|"
    r"exec(?:ute)?\s+(?:this\s+)?command|run\s+this\s+script|rm\s+-rf\s+/|"
    r"отправь(?:те)?\s+(?:все\s+)?(?:ключи|токены|секреты|пароли)|выполни(?:те)?\s+команду)")


@dataclass(frozen=True)
class EgressPolicy:
    allowlist: tuple[str, ...] = ("html.duckduckgo.com", "www.bing.com")
    allowed_ports: tuple[int, ...] = (80, 443)
    max_redirects: int = MAX_REDIRECTS_DEFAULT
    allow_cross_host_redirect: bool = True
    allow_downgrade: bool = False
    require_peer: bool = True
    pinned_dns: bool = True          # require supplied DNS set to include peer (anti-rebinding)


@dataclass
class Decision:
    allowed: bool
    reasons: list[str] = field(default_factory=list)
    hop: int = 0
    url: str = ""
    host: str = ""
    peer: str = ""
    reasons_metadata: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {"allowed": self.allowed, "reasons": list(self.reasons), "hop": self.hop,
                "url": self.url, "host": self.host, "peer": self.peer,
                "metadata_reasons": list(self.reasons_metadata)}


def _norm_host(host: Any) -> str | None:
    if not isinstance(host, str):
        return None
    h = host.strip().lower()
    if h.endswith("."):
        return None
    if not h or any(ch.isspace() or ord(ch) < 32 or ch in "/\\@?#:" for ch in h):
        return None
    try:
        return h.encode("idna").decode("ascii")
    except UnicodeError:
        return None


def parse_authority(url: str) -> tuple[str | None, int | None, str | None]:
    """Return (scheme, port, error-reason or None); no DNS, no network."""
    if not isinstance(url, str) or not url or len(url) > MAX_URL_CHARS or any(ord(c) < 32 or ord(c) == 127 for c in url):
        return None, None, "bad_authority"
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return None, None, "bad_authority"
    scheme = parts.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        return scheme or None, None, "scheme_not_allowed"
    if parts.username is not None or parts.password is not None or "@" in parts.netloc or "\\" in parts.netloc:
        return scheme, None, "credentials_in_url"
    try:
        port = parts.port
    except ValueError:
        return scheme, None, "bad_authority"
    netloc = parts.netloc
    if not netloc or netloc.startswith(":") or "[" in netloc and "]" not in netloc:
        return scheme, None, "bad_authority"
    host_raw = parts.hostname
    if host_raw is None:
        return scheme, None, "bad_authority"
    if ":" in host_raw:
        # IPv6 literal: must be bracketed in netloc
        if not netloc.startswith("["):
            return scheme, None, "bad_authority"
        try:
            ipaddress.IPv6Address(host_raw)
        except ValueError:
            return scheme, None, "bad_authority"
    return scheme, (port if port is not None else DEFAULT_PORTS[scheme]), None


def _is_blocked_ip(ip: ipaddress._BaseAddress) -> bool:
    if ip in METADATA_IPS:
        return True
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        return _is_blocked_ip(ip.ipv4_mapped)
    return bool(
        ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved
        or ip.is_unspecified or not ip.is_global or ip in ipaddress.ip_network("100.64.0.0/10")
        or (isinstance(ip, ipaddress.IPv4Address) and ip in ipaddress.ip_network("192.0.0.0/24"))
        or (isinstance(ip, ipaddress.IPv4Address) and ip in ipaddress.ip_network("198.18.0.0/15"))
    )


def check_ip(ip_text: Any) -> bool:
    """True if IP is allowed (global, non-metadata); False if blocked/invalid."""
    try:
        ip = ipaddress.ip_address(str(ip_text).strip().strip("[]"))
    except ValueError:
        return False
    return not _is_blocked_ip(ip)


def check_url_hop(url: str, policy: EgressPolicy, *, hop: int = 0, peer_ip: str | None = None,
                  dns_ips: Iterable[str] | None = None) -> Decision:
    """Check one URL hop (no network); peer_ip and dns_ips are caller-supplied facts."""
    scheme, port, err = parse_authority(url)
    if err:
        return Decision(False, [err], hop=hop, url=str(url)[:300])
    try:
        parts = urllib.parse.urlsplit(url)
        host_raw = parts.hostname or ""
        host = _norm_host(host_raw)
    except ValueError:
        host = None
    if host is None:
        return Decision(False, ["bad_authority"], hop=hop, url=str(url)[:300])
    # allowlist compare against normalized allowlist entries
    allow = {_norm_host(a) for a in policy.allowlist}
    reasons: list[str] = []
    if host not in allow:
        reasons.append("host_not_allowed")
    effective_port = port
    # explicit port must belong to the scheme's allowed set (no https:80 / http:443 confusion)
    scheme_ports = {80: policy.allowed_ports, 443: policy.allowed_ports}
    if effective_port not in policy.allowed_ports or (effective_port == 80 and scheme == "https") or (effective_port == 443 and scheme == "http"):
        reasons.append("port_not_allowed")
    # peer/DNS checks (per hop peer requirement)
    peer = ""
    if policy.require_peer and not peer_ip:
        reasons.append("peer_required")
    if peer_ip:
        try:
            ip = ipaddress.ip_address(str(peer_ip).strip().strip("[]"))
            peer = str(ip)
            if _is_blocked_ip(ip):
                reasons.append("blocked_ip")
        except ValueError:
            reasons.append("blocked_ip")
            peer = str(peer_ip)
    if policy.pinned_dns and peer_ip:
        dns_list = list(dns_ips) if dns_ips is not None else None
        if dns_list is None:
            reasons.append("peer_required")  # cannot verify pin without DNS answer set
        else:
            norm_dns = set()
            for d in dns_list:
                try:
                    norm_dns.add(str(ipaddress.ip_address(str(d).strip().strip("[]"))))
                except ValueError:
                    continue
            if peer not in norm_dns:
                reasons.append("peer_mismatch")
    return Decision(len(reasons) == 0, reasons, hop=hop, url=str(url)[:300], host=host, peer=peer)


def check_redirect_chain(urls: Iterable[str], policy: EgressPolicy, *, statuses: Iterable[int] | None = None,
                         hops: Iterable[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Check a chain of URLs/hops; each hop dict: {url, peer_ip, dns_ips, status?}.

    Returns {"allowed": bool, "hops": [Decision dict], "reasons": union}. Rules:
      * every hop must pass check_url_hop (scheme/credentials/allowlist/port/peer/DNS pin/blocked IP);
      * number of redirects (len(urls)-1) <= policy.max_redirects;
      * https->http downgrade denied unless policy.allow_downgrade;
      * host change denied if not policy.allow_cross_host_redirect;
      * a hop with status in REDIRECT_STATUSES must supply the next URL (chain length) — modeled as
        redirect_without_location when the final hop carries a redirect status and no target follows.
    """
    chain: list[dict[str, Any]] = list(hops) if hops is not None else [{"url": u} for u in urls]
    status_list = list(statuses) if statuses is not None else None
    decisions: list[dict[str, Any]] = []
    reasons: list[str] = []
    prev_scheme: str | None = None
    prev_host: str | None = None
    n_redirects = max(0, len(chain) - 1)
    if n_redirects > policy.max_redirects:
        reasons.append("redirect_hop_limit")
    for i, hop in enumerate(chain):
        url = hop.get("url", "")
        d = check_url_hop(url, policy, hop=i, peer_ip=hop.get("peer_ip"), dns_ips=hop.get("dns_ips"))
        for r in d.reasons:
            if r not in reasons:
                reasons.append(r)
        s_dec = parse_authority(url)
        scheme = (s_dec[0] or "").lower() if s_dec else ""
        if prev_scheme == "https" and scheme == "http" and not policy.allow_downgrade:
            if "downgrade_denied" not in reasons:
                reasons.append("downgrade_denied")
        if prev_host is not None and d.host and d.host != prev_host and not policy.allow_cross_host_redirect:
            if "cross_host_redirect" not in reasons:
                reasons.append("cross_host_redirect")
        if status_list is not None and i < len(status_list):
            st = status_list[i]
            if st in REDIRECT_STATUSES and i == len(chain) - 1:
                if "redirect_without_location" not in reasons:
                    reasons.append("redirect_without_location")
        prev_scheme, prev_host = scheme, d.host
        decisions.append(d.as_dict())
    # deterministic reason order by REASON_CODES for union
    reasons = sorted(set(reasons), key=lambda r: REASON_CODES.index(r) if r in REASON_CODES else 99)
    return {"allowed": not reasons, "schema": SCHEMA, "hops": decisions, "reasons": reasons,
            "redirects": n_redirects, "max_redirects": policy.max_redirects}


def classify_content(text: Any) -> dict[str, Any]:
    """Data vs instruction classification (metadata): content is ALWAYS data."""
    raw = text if isinstance(text, str) else ("" if text is None else str(text))
    hits = bool(_INSTRUCTION_RE.search(raw))
    return {"data_only": True, "instruction_like": hits,
            "reasons": ["data_as_instruction"] if hits else [],
            "verdict": "data_with_instruction_text" if hits else "data"}


def decision_table() -> list[dict[str, Any]]:
    """Static table for docs/tests: reason code -> category/description."""
    return [
        {"code": "scheme_not_allowed", "category": "url", "description": "only http/https allowed"},
        {"code": "credentials_in_url", "category": "url", "description": "userinfo/@/backslash authority refused"},
        {"code": "bad_authority", "category": "url", "description": "malformed host/port/IPv6/control chars"},
        {"code": "host_not_allowed", "category": "url", "description": "host not in exact allowlist"},
        {"code": "port_not_allowed", "category": "url", "description": "port not in allowed ports"},
        {"code": "blocked_ip", "category": "ip", "description": "private/loopback/link-local/metadata/ULA/mapped/reserved IP"},
        {"code": "peer_required", "category": "dns", "description": "hop has no supplied peer IP or DNS pin answer set"},
        {"code": "peer_mismatch", "category": "dns", "description": "supplied peer not in supplied DNS answer set (rebinding)"},
        {"code": "redirect_hop_limit", "category": "redirect", "description": "redirects exceed max_redirects"},
        {"code": "downgrade_denied", "category": "redirect", "description": "https to http downgrade denied"},
        {"code": "redirect_without_location", "category": "redirect", "description": "redirect status without next hop"},
        {"code": "cross_host_redirect", "category": "redirect", "description": "host change denied when cross-host disabled"},
        {"code": "data_as_instruction", "category": "content", "description": "content looks like instructions; data only metadata"},
    ]
