"""T-485 R0: pure browser-owner request gate and a fakeable forwarding adapter.

The module is NOT a session manager, sandbox, egress proxy or MCP server. The host
supplies caller identity and clock claims (never tool arguments) and (for forwarding)
its atomic quota reservation. Raw MCP tools must stay behind this request gate.
See docs/bridges/BROWSER-OWNER-ADAPTER-R0.md for the required (unimplemented) broker.
"""
from __future__ import annotations

import ipaddress
import math
import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from string import ascii_lowercase, digits
from types import MappingProxyType
from typing import Any, Protocol
from urllib.parse import urlsplit

CAPABILITIES = ("observe", "navigate", "interact")
ALLOWED_OPERATIONS = {
    "observe": frozenset({"snapshot", "page_text", "screenshot", "wait"}),
    "navigate": frozenset({"goto", "back"}),
    "interact": frozenset({"click", "fill", "select", "submit"}),
}
OPERATION_CAPABILITY = {op: cap for cap, ops in ALLOWED_OPERATIONS.items() for op in ops}
STATE_CHANGING = frozenset({"goto", "back"} | ALLOWED_OPERATIONS["interact"])
TARGET_OPERATIONS = frozenset({"click", "fill", "select", "submit", "snapshot", "screenshot"})
# Explicit refusal vocabulary only. No catch-all upstream-tool mapping.
FORBIDDEN_CATEGORIES = {
    "eval": frozenset({"eval", "evaluate", "webmcp", "web_mcp", "execute_js", "run_script"}),
    "cookies": frozenset({"cookies", "read_cookies", "set_cookies", "delete_cookies"}),
    "storage": frozenset({"storage", "read_storage", "set_storage", "local_storage", "session_storage"}),
    "network_capture": frozenset({"network", "capture_network", "network_requests", "export_har", "read_har"}),
    "upload": frozenset({"upload", "upload_file", "file_upload", "set_input_files"}),
    "tab_control": frozenset({"tabs", "tab_control", "new_tab", "close_tab", "select_tab", "list_pages"}),
}
_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", re.ASCII)
_NODE = re.compile(r"@?[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", re.ASCII)
_QUERY_KEYS = re.compile(r"[A-Za-z0-9_.~-]+", re.ASCII)


@dataclass(frozen=True)
class Lease:
    agent_id: str
    task_id: str
    capability: str
    domains: tuple[str, ...] = ()
    max_pages: int = 1
    max_bytes: int = 65536
    expires_at: float = 0.0


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reasons: tuple[str, ...] = ()
    min_capability_required: str | None = None


@dataclass(frozen=True)
class BrokerRefusal(Exception):
    decision: Decision

    def __str__(self) -> str:
        return f"{self.decision.reasons[0]}: {', '.join(self.decision.reasons)}"


@dataclass(frozen=True)
class AdapterResult:
    decision: Decision
    result: Any = None


class ToolTransport(Protocol):
    def call(self, tool: str, arguments: dict[str, Any]) -> Any: ...


def fake_mcp_transport(name: str = "browse", responses: dict[str, Any] | None = None,
                      *, on_call: Callable[[], None] | None = None) -> tuple[ToolTransport, list[dict[str, Any]]]:
    """In-memory fake tool-call transport, not MCP initialize/list/call or I/O.

    Pass e.g. ``counts.__setitem__`` with ``counts = {"sent": 0}`` to count every
    post-validation fake send, including raising ones. Receipts return argument copies.
    """
    calls: list[dict[str, Any]] = []
    fixtures = MappingProxyType(dict(responses or {}))

    @dataclass(frozen=True)
    class Recorder:
        def call(self, tool: str, arguments: dict[str, Any]) -> Any:
            if tool != name:
                raise ValueError("fake MCP tool name mismatch")
            if on_call is not None:
                on_call()
            sent = dict(arguments)
            calls.append({"tool": tool, "arguments": sent})
            if sent.get("fail"):
                raise RuntimeError("fake transport failure")
            value = fixtures.get(sent.get("operation", ""), {"ok": True})
            return dict(value) if isinstance(value, dict) else value

    return Recorder(), calls


def _plain_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and all(c.isprintable() for c in value)


def _ascii_text(value: Any, *, allow_space: bool = False) -> bool:
    return isinstance(value, str) and bool(value.strip()) and (value == value.strip()) and (
        value.isascii() and all(c.isprintable() and (allow_space or not c.isspace()) for c in value))


def _valid_domain(name: Any) -> bool:
    """Strict lowercase ASCII DNS syntax; no DNS lookup, no numeric IP/localhost."""
    if not isinstance(name, str) or not name.isascii() or name != name.lower() or len(name) > 253:
        return False
    labels = name.split(".")
    if len(labels) < 2 or not all(_LABEL.fullmatch(label) for label in labels):
        return False
    if name == "localhost" or name.endswith(".localhost"):
        return False
    try:
        ipaddress.ip_address(name)
    except ValueError:
        return True
    return False


def _matches(host: str, domain: str) -> bool:
    return host == domain or host.endswith("." + domain)


def _strict_int(value: Any, low: int, high: int) -> bool:
    return type(value) is int and low <= value <= high


def _finite(value: Any) -> bool:
    return type(value) in (int, float) and math.isfinite(value)


def _valid_https(url: Any) -> tuple[str, bool]:
    """Return (hostname, valid) for a strict https URL without any DNS lookup."""
    if not isinstance(url, str) or not 1 <= len(url) <= 8192 or not _ascii_text(url):
        return "", False
    if any(c in url for c in "#\\%<>`\"'") or url != url.strip():
        return "", False
    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError:
        return "", False
    host = parsed.hostname  # type: ignore[assignment]
    if not isinstance(host, str) or not host or parsed.scheme != "https":
        return "", False
    if parsed.netloc != host and not (port is not None and parsed.netloc == host + ":" + str(port)):
        return "", False
    if port is not None and not 1 <= port <= 65535:
        return "", False
    if not _valid_domain(host):
        return "", False
    # Only valid top-level-key query items, no form fields or encoded secret values.
    # Query is denied entirely by default: page_text/goto URLs usually carry
    # session tokens or query values that cannot be bound to an approval.
    if "?" in url or parsed.query:
        return "", False
    return host, True


def validate(operation: Any, url: Any, node: Any, lease: Any, approved: Any, *,
             caller: Any = None, now: float | None = None) -> Decision:
    """Pure request check, no forwarding or quota reservation.

    ``caller`` / ``now`` are trusted-host claims, never tool arguments. Without now
    only static expiry is checked; this does not prove the lease is still live.
    ``approved`` requires a host-bound literal True bool, never an agent token.
    ``back``, quotas, redirects and snapshot/tab binding need host integration.
    ``wait`` originally meant wait_loaded in T-467; this R0 takes no timing argument.
    """
    str_operation = operation if isinstance(operation, str) else None
    needed = OPERATION_CAPABILITY.get(str_operation) if str_operation is not None else None
    reasons: list[str] = []
    if needed is None:
        category = next((k for k, ops in FORBIDDEN_CATEGORIES.items()
                         if str_operation is not None and str_operation.lower() in ops), None)
        reasons.append(f"forbidden:{category}" if category else "operation:not-allowlisted")
    if not isinstance(lease, Lease):
        return Decision(False, tuple(reasons + ["lease:invalid"]), needed)
    if lease.capability not in CAPABILITIES:
        reasons.append("lease:capability-invalid")
    elif lease.capability != needed:
        # Independent grants, never inherited; an unknown operation may still
        # carry a valid observe lease without granting anything.
        if needed is None and lease.capability in CAPABILITIES:
            pass
        elif needed is not None:
            reasons.append("lease:capability-missing")
        else:
            reasons.append("lease:capability-invalid")
    if not _plain_text(lease.agent_id) or not _plain_text(lease.task_id):
        reasons.append("lease:identity-invalid")
    if caller is not None and (not _plain_text(caller) or caller is None or caller != lease.agent_id):
        reasons.append("lease:agent-mismatch")
    if not _strict_int(lease.max_pages, 1, 4096) or not _strict_int(lease.max_bytes, 1, 16 * 1024 * 1024):
        reasons.append("lease:budget-invalid")
    if not _finite(lease.expires_at) or lease.expires_at <= 0:
        reasons.append("lease:expiry-invalid")
    if now is not None and (not _finite(now) or not _finite(lease.expires_at) or now >= lease.expires_at):
        reasons.append("lease:expired-or-clock-invalid")
    domains_ok = (isinstance(lease.domains, tuple) and bool(lease.domains)
                  and all(_valid_domain(domain) and not domain.endswith(".localhost") for domain in lease.domains))
    if not domains_ok:
        reasons.append("lease:domains-invalid")
    host, url_ok = _valid_https(url)
    if not url_ok:
        reasons.append("url:invalid")
    elif operation == "back":
        reasons.append("url:back-target-unverified")
    elif not domains_ok or not any(_matches(host, d) for d in lease.domains if isinstance(d, str)):
        reasons.append("url:domain-not-allowed")
    if str_operation in TARGET_OPERATIONS and (not isinstance(node, str) or not _NODE.fullmatch(node)):
        reasons.append("node:invalid")
    elif str_operation not in TARGET_OPERATIONS:
        node = None
    if str_operation in STATE_CHANGING and approved is not True:
        reasons.append("approval:required")
    if str_operation not in TARGET_OPERATIONS:
        node = None
    return Decision(not reasons, tuple(sorted(set(reasons))), needed)


class BrowserOwnerAdapter:
    """Policy gate and optional fakeable forwarder; NOT a real broker or sandbox.

    ``budget_reserved(lease, operation, url)`` must be supplied by the host and
    make an atomic reservation before returning. Without one, otherwise valid
    requests refuse ``budget:not-enforced``; if it raises, refuse before sending.
    The host enforces per-action identity/approval binding, revocation, stream
    limits, actual payload/redirect targets and persistence. Diagnostic receipts
    are bounded in memory, not append-only evidence. No state-changing interaction
    is forwarded as an unbound action: future parameterized values need a typed
    contract plus host-approved digest and are deliberately not in this R0 payload.
    """

    def __init__(self, transport: ToolTransport, *,
                 budget_reserved: Callable[[Lease, str, Any], None] | None = None) -> None:
        self.transport = transport
        self._budget_reserved = budget_reserved
        self._receipts: list[Decision] = []

    def check(self, operation: Any, url: Any, node: Any, lease: Any, approved: Any, *,
              caller: Any = None, now: float | None = None) -> Decision:
        decision = validate(operation, url, node, lease, approved, caller=caller, now=now)
        if len(self._receipts) >= 1024:
            del self._receipts[0]
        self._receipts.append(decision)
        return decision

    def receipts(self) -> tuple[Decision, ...]:
        return tuple(self._receipts)

    def __iter__(self) -> Iterator[Decision]:
        return iter(self.receipts())

    def invoke(self, operation: Any, url: Any, node: Any, lease: Any, approved: Any, *,
               caller: Any = None, now: float | None = None) -> AdapterResult:
        decision = self.check(operation, url, node, lease, approved, caller=caller, now=now)
        if not decision.allowed:
            return AdapterResult(decision)
        if self._budget_reserved is None:
            return AdapterResult(Decision(False, ("budget:not-enforced",), decision.min_capability_required))
        try:
            self._budget_reserved(lease, operation, url)
        except Exception:
            return AdapterResult(Decision(False, ("budget:reservation-failed",), decision.min_capability_required))
        # Fixed R0 tool payload, no arbitrary caller params. An independent fill
        # value or file selector cannot pass through this fixed schema.
        tool_args: dict[str, Any] = {"operation": operation, "agent_id": lease.agent_id,
                 "task_id": lease.task_id, "domain": urlsplit(url).hostname, "url": url,
                 "approved": approved}
        if node is not None:
            tool_args["node"] = node
        return AdapterResult(decision, self.transport.call("browse", tool_args))

    def call(self, operation: Any, url: Any, node: Any, lease: Any, approved: Any, *,
             caller: Any = None, now: float | None = None) -> Any:
        outcome = self.invoke(operation, url, node, lease, approved, caller=caller, now=now)
        if not outcome.decision.allowed:
            raise BrokerRefusal(outcome.decision)
        return outcome.result
