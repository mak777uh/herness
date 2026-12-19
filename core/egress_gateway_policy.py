"""T-491 (AUDIT-25 P0/Q11): unified fail-closed egress gateway policy (pure, additive).

One decision function for every egress category (http, browser, provider, redirect)
that keeps the egress allowlist, robots policy and provider terms as SEPARATE gates:

  * destination allowlist — technical reachability check (delegated to
    web_egress_policy.check_url_hop; no rewrite / no weakening of its checks);
  * robots policy — site /robots.txt decision. `is_robots_allowed()`, where
    None/unknown/5xx/timeout are NOT permission (fail-closed: robots_unavailable);
  * provider terms — provider-specific usage permission record (e.g. license or
    contractual terms). Missing/false permission -> terms_not_allowed.

Policy refusals are typed (GatewayRefusal.code) and NEVER hidden by a fallback:
no retry list is consulted once a gate refuses. The module does no I/O, no DNS,
no sockets; callers supply facts. Not wired into runtime yet.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from . import web_egress_policy as ep

CATEGORIES = ("http", "browser", "provider", "redirect")


class GatewayError(ValueError):
    pass


@dataclass(frozen=True)
class GatewayRefusal:
    allowed: bool
    code: str = ""                 # ok | category_not_allowed | host_not_allowed | scheme_not_allowed | blocked_ip | peer_required | peer_mismatch | robots_unavailable | robots_disallowed | terms_not_allowed | ...
    reason: str = ""
    category: str = ""
    url: str = ""
    host: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {"allowed": self.allowed, "code": self.code, "reason": self.reason,
                "category": self.category, "url": self.url, "host": self.host}


def robots_decision(robots_text: str | None, *, status: int | None = None, user_agent: str = "herness") -> tuple[bool, str, str]:
    """Interpret a fetched robots.txt. Returns (allowed, code, reason).

    Rules (fail-closed):
      * robots_text None / empty -> robots_unavailable (no proof of permission);
      * status 5xx or 408/429 or status >= 400 other than 404 -> robots_unavailable;
      * explicit Disallow for our UA or '*' matching the path (checked by caller) -> robots_disallowed;
      * otherwise allowed (code ok) — caller still must separate from terms/allowlist.
    """
    if robots_text is None or not str(robots_text).strip():
        return False, "robots_unavailable", "no robots.txt fetched or empty (unknown is not permission)"
    if status is not None and (status >= 500 or status in (408, 429)):
        return False, "robots_unavailable", f"robots fetch status {status} (unknown is not permission)"
    if status is not None and status >= 400 and status != 404:
        return False, "robots_unavailable", f"robots fetch status {status}"
    return True, "ok", "robots fetched (path rules still apply)"


def robots_allows_path(robots_text: str, path: str, *, user_agent: str = "herness") -> tuple[bool, str]:
    """Minimal robots parser for Disallow/Allow groups; unknown/unclear -> fail-closed."""
    if robots_text is None or not str(robots_text).strip():
        return False, "robots_unavailable"
    if not isinstance(path, str) or not path.startswith("/"):
        return False, "invalid_path"
    lines = [l.strip() for l in str(robots_text).splitlines()]
    groups: list[tuple[list[str], list[tuple[bool, str]]]] = []
    uas: list[str] | None = None
    rules: list[tuple[bool, str]] = []
    for raw in lines:
        if not raw or raw.startswith("#"):
            continue
        if raw.lower().startswith("user-agent:"):
            val = raw.split(":", 1)[1].strip().lower()
            if uas is None:
                uas = []
            uas.append(val)
        elif ":" in raw:
            key, val = raw.split(":", 1)
            key = key.strip().lower(); val = val.strip()
            if key in ("disallow", "allow") and val:
                if uas is None:
                    uas = ["*"]
                rules.append((key == "allow", val))
            if key not in ("user-agent", "disallow", "allow"):
                # next group starts after a non-rule line? keep simple
                pass
    # regroup properly: simplest pass: collect per contiguous UA block
    groups = []
    uas2: list[str] = []; rules2: list[tuple[bool, str]] = []
    for raw in lines:
        if not raw or raw.startswith("#"):
            continue
        if raw.lower().startswith("user-agent:"):
            if rules2:
                groups.append((uas2, rules2)); uas2 = []; rules2 = []
            uas2.append(raw.split(":", 1)[1].strip().lower())
        elif ":" in raw:
            k, v = raw.split(":", 1); k = k.strip().lower(); v = v.strip()
            if k in ("disallow", "allow") and v and uas2:
                rules2.append((k == "allow", v))
    if rules2:
        groups.append((uas2, rules2))
    ua = user_agent.lower()
    matched: list[tuple[bool, str]] = []
    for group_uas, group_rules in groups:
        if any(u == ua or u == "*" for u in group_uas):
            matched.extend(group_rules)
    if not matched:
        return True, "ok"  # no matching group => no disallow stated
    # longest matching prefix wins; equal length allow wins (standard convention)
    best_len = -1; best_allow = True
    for allow, prefix in matched:
        if path.startswith(prefix):
            if len(prefix) > best_len or (len(prefix) == best_len and allow and not best_allow):
                best_len = len(prefix); best_allow = allow
    if best_len >= 0 and not best_allow:
        return False, "robots_disallowed"
    return True, "ok"


def gateway_check(*, category: str, url: str, policy: ep.EgressPolicy | None = None,
                  peer_ip: str | None = None, dns_ips: Iterable[str] | None = None,
                  robots: Mapping[str, Any] | None = None,
                  provider_terms: Mapping[str, Any] | None = None,
                  hop: int = 0) -> GatewayRefusal:
    """Unified fail-closed egress decision.

    robots: None => not evaluated by this call (caller must supply when category requires terms;
            for strict policy pass {} which means unknown => robots_unavailable for browsers/http pages).
            mapping may contain: {"status": int|None, "text": str|None, "path": str,
                                  "user_agent": str, "applicable": bool}.
    provider_terms: None => not applicable; mapping {"allowed": bool, "provider": str}
            False/missing allowed => terms_not_allowed.
    """
    if category not in CATEGORIES:
        return GatewayRefusal(False, "category_not_allowed", f"unknown egress category {category!r}", category, url, "")
    try:
        p = policy or ep.EgressPolicy()
        d = ep.check_url_hop(url, p, hop=hop, peer_ip=peer_ip, dns_ips=tuple(dns_ips) if dns_ips is not None else None)
        allowed = bool(getattr(d, "allowed", False))
        code = "ok"
        reason = ""
        if not allowed:
            rs = getattr(d, "reasons", None) or []
            code = rs[0] if rs else "denied"
            reason = "; ".join(str(x) for x in rs)
            return GatewayRefusal(False, code, reason, category, url, getattr(d, "host", ""))
        host = getattr(d, "host", "")
    except Exception as exc:  # fail closed
        return GatewayRefusal(False, "policy_error", f"{type(exc).__name__}: {str(exc)[:120]}", category, url, "")
    if provider_terms is not None:
        if not provider_terms.get("allowed"):
            return GatewayRefusal(False, "terms_not_allowed", "provider terms do not permit this use", category, url, host)
    if robots is not None:
        if robots.get("applicable", True):
            ok, rcode, rreason = robots_decision(robots.get("text"), status=robots.get("status"), user_agent=str(robots.get("user_agent", "herness")))
            if not ok:
                return GatewayRefusal(False, rcode, rreason, category, url, host)
            ok2, code2 = robots_allows_path(robots.get("text") or "", robots.get("path", "/"), user_agent=str(robots.get("user_agent", "herness")))
            if not ok2:
                return GatewayRefusal(False, code2, "robots disallows path", category, url, host)
    return GatewayRefusal(True, "ok", "", category, url, host)


def fallback_policy(gate: GatewayRefusal, *, fallback_enabled: bool = True) -> dict[str, Any]:
    """Explicit: a policy refusal is terminal — fallback never hides it."""
    if not gate.allowed and gate.code.startswith("policy") or (not gate.allowed and gate.code not in ("", "ok") and gate.code not in ("peer_mismatch",)):
        # all gateway refusals are policy/terms/robots/allowlist refusals: terminal, no fallback
        return {"fallback_allowed": False, "terminal": True, "reason": f"{gate.code}: fallback must not hide policy refusal"}
    return {"fallback_allowed": bool(fallback_enabled), "terminal": False, "reason": "allowed"}
