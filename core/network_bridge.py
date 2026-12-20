"""T-484 (BROWSER-BRIDGE-R0): one thin typed bridge in front of the existing HTTP fetch.

Design: a single request envelope -> policy -> backend (fetch now; browser/headless later)
-> typed response. Default-deny: only explicitly allowlisted exact hosts are reachable,
the per-request byte cap is clamped to webfetch's server ceiling, and a fetch function
must be injected for tests (no network is opened by this module at import or in tests).
This is a policy boundary, not a sandbox; it adds no new network permission and does
not alter existing net_security/webfetch behaviour. Future backends implement the
same Backend protocol (fetch(request) -> WebResult-like dict).
"""
from __future__ import annotations
import urllib.parse
from dataclasses import dataclass, field
from typing import Callable, Mapping

BRIDGE_SCHEMA = "herness.network-bridge.r0.v1"
# Small explicit default: empty means no host is allowed until configured.
DEFAULT_ALLOWLIST: frozenset[str] = frozenset()

@dataclass(frozen=True)
class BridgeRequest:
    op: str                       # "fetch" | "status"
    agent_id: str = ""
    task_id: str = ""
    capability: str = ""          # must be "network.fetch" for fetch
    url: str = ""
    max_bytes: int = 200_000
    timeout: float = 20.0

@dataclass
class BridgeResponse:
    ok: bool
    status: int = 0
    kind: str = "error"           # ok / blocked / refused / not_found / error
    text: str = ""
    error: str = ""
    error_kind: str = ""
    url: str = ""
    truncated: bool = False
    backend: str = "http"
    data_only: bool = True
    schema: str = BRIDGE_SCHEMA

    def to_dict(self) -> dict:
        return {"ok": self.ok, "status": self.status, "kind": self.kind, "text": self.text,
                "error": self.error, "error_kind": self.error_kind, "url": self.url,
                "truncated": self.truncated, "backend": self.backend,
                "data_only": self.data_only, "schema": self.schema}


class Backend:
    name = "abstract"
    def fetch(self, url: str, *, max_bytes: int, timeout: float) -> Mapping:  # pragma: no cover - interface
        raise NotImplementedError


class HttpFetchBackend(Backend):
    """Delegates to existing core.webfetch.fetch; callable injected for deterministic tests."""
    name = "http"
    def __init__(self, fetcher: Callable | None = None):
        self._fetcher = fetcher
    def fetch(self, url: str, *, max_bytes: int, timeout: float) -> Mapping:
        if self._fetcher is None:
            from . import webfetch  # local import: no network side effects on import
            result = webfetch.fetch(url, max_bytes=max_bytes, timeout=int(max(1, timeout)))
            return result.to_dict() | {"ok": result.ok, "text": result.text}
        result = self._fetcher(url, max_bytes=max_bytes, timeout=timeout)
        if isinstance(result, Mapping):
            return dict(result)
        return {"ok": bool(getattr(result, "ok", False)), "status": getattr(result, "status", 0),
                "kind": getattr(result, "kind", "error"), "text": getattr(result, "text", ""),
                "error": getattr(result, "error", ""), "url": getattr(result, "url", url),
                "truncated": bool(getattr(result, "truncated", False))}


def _host_of(url: str) -> str | None:
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    if parts.username or parts.password:
        return None
    return parts.hostname.lower()


def _clamp_bytes(value) -> int:
    try:
        b = int(value)
    except (TypeError, ValueError):
        b = 200_000
    b = max(1, b)
    try:
        from .net_security import MAX_FETCH_BYTES, clamp_max_bytes
        return int(clamp_max_bytes(min(b, int(MAX_FETCH_BYTES))))
    except Exception:
        return min(b, 1_000_000)


class NetworkBridge:
    """Policy gate + typed envelope over one or more fetch backends.

    allowlist: exact lowercase hostnames; empty = all refused (no implicit network).
    capability_check(agent_id, task_id, capability, url) may be injected (e.g. LeaseTable);
    returns None/True to allow or a refusal string to deny. Without it only explicit
    capability == "network.fetch" plus allowlist is checked (no implicit bypass).
    """
    def __init__(self, *, allowlist: frozenset[str] | set[str] = DEFAULT_ALLOWLIST,
                 backend: Backend | None = None,
                 capability_check: Callable[..., object] | None = None,
                 limits: Mapping | None = None, use_facade: bool = False):
        self.allowlist = frozenset(h.strip().lower() for h in allowlist if h and h.strip())
        self.backend = backend or HttpFetchBackend()
        self.capability_check = capability_check
        self.use_facade = use_facade is True
        limits = dict(limits or {})
        self.max_bytes_default = _clamp_bytes(limits.get("max_bytes", 200_000))
        self.timeout_default = float(limits.get("timeout", 20.0))

    def _refuse(self, error_kind: str, error: str, *, kind: str = "refused", url: str = "") -> BridgeResponse:
        return BridgeResponse(ok=False, kind=kind, error_kind=error_kind, error=error, url=url,
                              backend=getattr(self.backend, "name", "http"))

    def handle(self, request: BridgeRequest) -> BridgeResponse:
        if request.op == "status":
            return BridgeResponse(ok=True, status=200, kind="ok", text="ok",
                                  backend=getattr(self.backend, "name", "http"), data_only=True)
        if request.op != "fetch":
            return self._refuse("unknown-op", f"unsupported op: {request.op}")
        if request.capability != "network.fetch":
            return self._refuse("capability-required", "capability network.fetch required")
        host = _host_of(request.url)
        if host is None:
            return self._refuse("bad-url", "only http(s) URL without credentials allowed")
        if host not in self.allowlist:
            return self._refuse("host-not-allowed", f"host not in allowlist: {host}")
        # A literal private/special IP host must never be network-reachable
        # merely because an operator added it verbatim to allowlist. Names
        # still need a DNS-aware fetcher (this helper does no DNS lookup).
        import ipaddress
        try:
            addr = ipaddress.ip_address(host.rstrip("."))
        except ValueError:
            addr = None
        if addr is not None and (addr.is_private or addr.is_loopback or addr.is_link_local or addr.is_reserved or addr.is_multicast or addr.is_unspecified):
            return self._refuse("blocked-ip", "IP literal is not a public unicast address")
        if self.capability_check is not None:
            try:
                decision = self.capability_check(request.agent_id, request.task_id, request.capability, request.url)
            except Exception as exc:  # fail closed on checker errors
                return self._refuse("capability-check-error", f"checker error: {type(exc).__name__}")
            if decision not in (None, True, ""):
                code = decision.get("code", "capability-denied") if isinstance(decision, Mapping) else str(decision)
                return self._refuse("capability-denied", str(code))
        max_bytes = _clamp_bytes(min(request.max_bytes or self.max_bytes_default, self.max_bytes_default))
        timeout = min(request.timeout, self.timeout_default)
        if self.use_facade:
            return self._facade_response(request, max_bytes=max_bytes, timeout=timeout)
        try:
            raw = dict(self.backend.fetch(request.url, max_bytes=max_bytes, timeout=timeout))
        except Exception as exc:
            return self._refuse("backend-error", f"backend error: {type(exc).__name__}")
        text = raw.get("text") or ""
        ok = bool(raw.get("ok", raw.get("kind") == "ok"))
        status = int(raw.get("status", 0) or 0)
        kind = raw.get("kind", "error")
        return BridgeResponse(ok=ok, status=status, kind=kind, text=text,
                              error=str(raw.get("error", "") or ""),
                              error_kind="" if ok else str(raw.get("kind", "fetch-failed")),
                              url=str(raw.get("url", request.url) or request.url),
                              truncated=bool(raw.get("truncated", False)),
                              backend=getattr(self.backend, "name", "http"), data_only=True)



    def _facade_response(self, request: BridgeRequest, *, max_bytes: int, timeout: float) -> BridgeResponse:
        """Opt-in facade path; checks above already passed, so no recursion back to handle.

        The facade gets a tiny internal transport with the same allowlist and
        injected backend. No second capability invocation: the outer bridge
        already ran it once. Unavailability is typed refusal; never raw output.
        """
        from .web_search_facade import search_or_fetch
        class _InnerBridge:
            allowlist = self.allowlist
            backend = self.backend
            def handle(self, inner):
                if inner.op != "fetch" or inner.url != request.url or inner.max_bytes != max_bytes or inner.timeout != timeout:
                    return BridgeResponse(ok=False, kind="refused", error_kind="inner-request-mismatch", error="facade changed validated request")
                try:
                    raw = dict(self.backend.fetch(inner.url, max_bytes=inner.max_bytes, timeout=inner.timeout))
                except Exception as exc:
                    return BridgeResponse(ok=False, kind="refused", error_kind="backend-error", error=f"backend error: {type(exc).__name__}")
                ok = bool(raw.get("ok", raw.get("kind") == "ok"))
                payload = dict(raw)
                payload["ok"] = ok
                payload["kind"] = raw.get("kind", "ok" if ok else "error")
                payload["status"] = int(raw.get("status", 0) or 0)
                payload["url"] = str(raw.get("url", inner.url) or inner.url)
                payload["truncated"] = bool(raw.get("truncated", False))
                return BridgeResponse(ok=ok, status=payload["status"], kind=payload["kind"], text=str(raw.get("text", "") or ""),
                                      error=str(raw.get("error", "") or ""), error_kind="" if ok else str(payload["kind"]),
                                      url=payload["url"], truncated=payload["truncated"], backend=getattr(self.backend, "name", "http"))
        try:
            facade = search_or_fetch(request.url, request.agent_id, request.task_id, "network.fetch",
                                     backend=_InnerBridge().backend, bridge=_InnerBridge(),
                                     max_bytes=max_bytes, timeout=timeout)
        except Exception as exc:
            return self._refuse("facade-error", f"facade error: {type(exc).__name__}", url=request.url)
        if not isinstance(facade, Mapping):
            return self._refuse("facade-error", "facade returned non-mapping", url=request.url)
        if not facade.get("ok"):
            code = str(facade.get("code") or facade.get("error_kind") or "facade-refused")
            detail = str(facade.get("detail") or facade.get("error") or code)
            return self._refuse(code, detail, kind="refused", url=request.url)
        return BridgeResponse(ok=True, status=int(facade.get("status", 0) or 0), kind="ok",
                              text=str(facade.get("text", "") or ""), url=str(facade.get("url") or request.url),
                              truncated=bool(facade.get("truncated", False)), backend="facade:" + str(facade.get("backend", getattr(self.backend, "name", "http"))), data_only=True)

def request_dict(payload: Mapping) -> BridgeRequest:
    """Accept a plain dict envelope: {op,url,agent_id,task_id,capability,max_bytes,timeout}."""
    return BridgeRequest(op=str(payload.get("op", "fetch")), agent_id=str(payload.get("agent_id", "")),
                         task_id=str(payload.get("task_id", "")), capability=str(payload.get("capability", "")),
                         url=str(payload.get("url", "")), max_bytes=int(payload.get("max_bytes", 200_000) or 200_000),
                         timeout=float(payload.get("timeout", 20.0) or 20.0))
