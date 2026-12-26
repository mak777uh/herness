"""CDP (Chrome DevTools Protocol) perception backend — stdlib only.

Provides read-only access to Chromium-based applications (Chrome, Edge, and
Electron apps launched with --remote-debugging-port) via their local CDP
endpoint.  No third-party packages required.

Typical flow:
    targets = list_targets(port=9222)
    ax = get_accessibility_tree(port, target_id)   # returns CDP AX nodes
    view = ax_to_nodes(ax)                        # normalized intermediate nodes

All network access is localhost-only by default.  No input, no writes.
"""
from __future__ import annotations

import base64
import ipaddress
import json
import os
import socket
import struct
import time
import urllib.request
from urllib.parse import urlsplit
from typing import Any

DEFAULT_PORT = 9222
DEFAULT_HOST = "127.0.0.1"


class CdpError(Exception):
    def __init__(self, code: str, message: str = "", **detail: Any):
        super().__init__(f"{code}: {message}" if message else code)
        self.code = code
        self.message = message
        self.detail = detail

    def to_dict(self) -> dict[str, Any]:
        return {"error": self.code, "message": self.message, **self.detail}



def _resolve_loopback_host(host: str, port: int) -> str:
    """Resolve an allowed local host once and return a numeric loopback address.

    Connections use the returned numeric address rather than resolving the host
    again. This prevents a local hostname from changing between validation and
    connect (including hosts-file/DNS rebinding).
    """
    candidate = str(host or "").strip().lower().strip("[]").rstrip(".")
    try:
        address = ipaddress.ip_address(candidate.split("%", 1)[0])
        if not address.is_loopback:
            raise ValueError("not a loopback address")
        return str(address)
    except ValueError:
        if candidate != "localhost":
            raise CdpError(
                "CDP_NON_LOOPBACK_HOST",
                "CDP connections are restricted to localhost or loopback IP addresses",
                host=str(host),
            )

    try:
        infos = socket.getaddrinfo(candidate, int(port), type=socket.SOCK_STREAM)
    except OSError as exc:
        raise CdpError(
            "CDP_NON_LOOPBACK_HOST",
            "localhost did not resolve to a verified loopback address",
            host=str(host),
            reason=type(exc).__name__,
        )

    addresses: list[str] = []
    for info in infos:
        sockaddr = info[4]
        if not sockaddr:
            continue
        resolved = str(sockaddr[0]).split("%", 1)[0]
        try:
            address = ipaddress.ip_address(resolved)
        except ValueError:
            raise CdpError(
                "CDP_NON_LOOPBACK_HOST",
                "localhost resolved to a non-IP address",
                host=str(host),
            )
        if not address.is_loopback:
            raise CdpError(
                "CDP_NON_LOOPBACK_HOST",
                "localhost resolved to a non-loopback address",
                host=str(host),
                resolved=resolved,
            )
        numeric = str(address)
        if numeric not in addresses:
            addresses.append(numeric)

    if not addresses:
        raise CdpError(
            "CDP_NON_LOOPBACK_HOST",
            "localhost did not resolve to any loopback address",
            host=str(host),
        )
    return addresses[0]


def _url_host(host: str) -> str:
    """Bracket an IPv6 literal when formatting an HTTP authority."""
    return f"[{host}]" if ":" in host else host


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Do not let a local debugging endpoint redirect the client to a remote host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def list_targets(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, timeout: float = 3.0) -> list[dict[str, Any]]:
    """Return the list of debuggable targets (pages, iframes, workers)."""
    numeric_host = _resolve_loopback_host(host, port)
    url = f"http://{_url_host(numeric_host)}:{int(port)}/json/list"
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)
        with opener.open(url, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return list(data) if isinstance(data, list) else []
    except Exception as exc:
        raise CdpError("CDP_UNAVAILABLE", f"cannot reach {url}: {type(exc).__name__}: {exc}", host=host, port=port)


def list_versions(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT, timeout: float = 3.0) -> dict[str, Any]:
    numeric_host = _resolve_loopback_host(host, port)
    url = f"http://{_url_host(numeric_host)}:{int(port)}/json/version"
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)
        with opener.open(url, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        raise CdpError("CDP_UNAVAILABLE", f"cannot reach {url}: {type(exc).__name__}: {exc}", host=host, port=port)


def _ws_connect(url: str, timeout: float = 5.0) -> socket.socket:
    parsed = urlsplit(str(url))
    if parsed.scheme not in ("ws", "wss") or not parsed.hostname:
        raise CdpError("CDP_BAD_URL", f"unsupported or malformed WebSocket URL: {url}")
    if parsed.username is not None or parsed.password is not None or parsed.fragment:
        raise CdpError("CDP_BAD_URL", "userinfo and fragments are not allowed in WebSocket URLs")
    host = parsed.hostname
    secure = parsed.scheme == "wss"
    try:
        port = parsed.port or (443 if secure else 80)
    except ValueError as exc:
        raise CdpError("CDP_BAD_URL", f"invalid WebSocket port: {exc}")
    numeric_host = _resolve_loopback_host(host, port)
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    sock = socket.create_connection((numeric_host, port), timeout=timeout)
    if secure:
        import ssl
        ctx = ssl.create_default_context()
        sock = ctx.wrap_socket(sock, server_hostname=host)
    key = base64.b64encode(os.urandom(16)).decode("ascii")
    req = (
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {parsed.netloc}\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        f"Sec-WebSocket-Key: {key}\r\n"
        "Sec-WebSocket-Version: 13\r\n"
        "\r\n"
    )
    sock.sendall(req.encode("ascii"))
    # read response headers
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = sock.recv(4096)
        if not chunk:
            raise CdpError("CDP_WS_HANDSHAKE_FAILED", "connection closed during handshake")
        buf += chunk
        if len(buf) > 65536:
            raise CdpError("CDP_WS_HANDSHAKE_FAILED", "headers too large")
    head, _ = buf.split(b"\r\n\r\n", 1)
    status_line = head.split(b"\r\n", 1)[0].decode("ascii", "replace")
    if "101" not in status_line:
        raise CdpError("CDP_WS_HANDSHAKE_FAILED", status_line)
    sock.settimeout(timeout)
    return sock


def _send_text(sock: socket.socket, text: str) -> None:
    data = text.encode("utf-8")
    # client frames must be masked
    mask = os.urandom(4)
    masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
    header = bytearray()
    header.append(0x81)  # FIN + text
    length = len(data)
    if length < 126:
        header.append(0x80 | length)
    elif length < 65536:
        header.append(0x80 | 126)
        header += struct.pack("!H", length)
    else:
        header.append(0x80 | 127)
        header += struct.pack("!Q", length)
    header += mask
    sock.sendall(bytes(header) + masked)


def _recv_frame(sock: socket.socket, timeout: float = 5.0) -> tuple[int, bytes]:
    sock.settimeout(timeout)
    # read at least 2 bytes
    def read_exact(n):
        buf = b""
        while len(buf) < n:
            chunk = sock.recv(n - len(buf))
            if not chunk:
                raise CdpError("CDP_WS_CLOSED", "connection closed")
            buf += chunk
        return buf
    b0, b1 = read_exact(2)
    opcode = b0 & 0x0F
    masked = bool(b1 & 0x80)
    length = b1 & 0x7F
    if length == 126:
        length = struct.unpack("!H", read_exact(2))[0]
    elif length == 127:
        length = struct.unpack("!Q", read_exact(8))[0]
    mask_key = read_exact(4) if masked else None
    payload = read_exact(length) if length else b""
    if masked and mask_key:
        payload = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))
    # handle control frames (ping/pong/close) transparently
    if opcode == 0x8:  # close
        raise CdpError("CDP_WS_CLOSED", "server closed connection")
    if opcode == 0x9:  # ping
        # send pong
        pong = bytearray([0x8A, len(payload)]) + (mask := os.urandom(4))
        pong += bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        sock.sendall(bytes(pong))
        return _recv_frame(sock, timeout)
    if opcode == 0xA:  # pong
        return _recv_frame(sock, timeout)
    # continuation (0x0) or text (0x1) or binary (0x2): accumulate
    if opcode == 0x1 or opcode == 0x2:
        return opcode, payload
    if opcode == 0x0:
        return 0, payload
    return opcode, payload


def call_method(ws_url: str, method: str, params: dict | None = None, timeout: float = 10.0) -> dict[str, Any]:
    """Send one CDP command over WebSocket and return its result dict."""
    sock = _ws_connect(ws_url, timeout=timeout)
    try:
        cmd = {"id": 1, "method": method, "params": params or {}}
        _send_text(sock, json.dumps(cmd))
        # read until a message with id==1
        deadline = time.time() + timeout
        while time.time() < deadline:
            opcode, payload = _recv_frame(sock, timeout=max(0.1, deadline - time.time()))
            if opcode in (0x1, 0x2, 0x0):
                try:
                    msg = json.loads(payload.decode("utf-8"))
                except json.JSONDecodeError:
                    continue
                if msg.get("id") == 1:
                    if "error" in msg:
                        raise CdpError("CDP_METHOD_ERROR", str(msg["error"]), method=method)
                    return msg.get("result", {})
        raise CdpError("CDP_TIMEOUT", f"no response to {method} within {timeout}s", method=method)
    finally:
        try:
            sock.close()
        except Exception:
            pass


def get_accessibility_tree(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT,
                          target_id: str | None = None, timeout: float = 10.0) -> dict[str, Any]:
    """Fetch the full accessibility tree of a target (or the first page target)."""
    targets = list_targets(host, port, timeout=timeout)
    if not targets:
        raise CdpError("CDP_NO_TARGETS", "no debuggable targets", host=host, port=port)
    if target_id is None:
        # prefer a page target
        for t in targets:
            if t.get("type") == "page":
                target_id = t.get("id")
                break
        if target_id is None:
            target_id = targets[0].get("id")
    chosen = None
    for t in targets:
        if t.get("id") == target_id:
            chosen = t
            break
    if chosen is None:
        raise CdpError("CDP_TARGET_NOT_FOUND", f"target {target_id} not found")
    ws_url = chosen.get("webSocketDebuggerUrl")
    if not ws_url:
        raise CdpError("CDP_NO_WS_URL", "target has no webSocketDebuggerUrl", target=chosen)
    return call_method(ws_url, "Accessibility.getFullAXTree", {}, timeout=timeout)


def ax_to_nodes(ax_result: dict[str, Any]) -> list[dict[str, Any]]:
    """Normalize CDP AX nodes into intermediate nodes (best-effort)."""
    nodes = ax_result.get("nodes") or []
    out: list[dict[str, Any]] = []
    for i, n in enumerate(nodes):
        role = (n.get("role") or {}).get("value") if isinstance(n.get("role"), dict) else n.get("role")
        name = (n.get("name") or {}).get("value") if isinstance(n.get("name"), dict) else n.get("name")
        props = {}
        for p in (n.get("properties") or []):
            if isinstance(p, dict) and "name" in p:
                v = p.get("value")
                if isinstance(v, dict):
                    v = v.get("value")
                props[p["name"]] = v
        bounds = None
        # CDP AX nodes don't carry bounds; leave None (caller may map via DOM)
        out.append({
            "kind": str(role or "unknown").lower(),
            "name": "" if name is None else str(name),
            "automation_id": str(n.get("backendDOMNodeId") or ""),
            "class": "",
            "bounds": bounds,
            "state": {"enabled": not bool(props.get("disabled")),
                      "offscreen": bool(props.get("offscreen") or False),
                      "focus": bool(props.get("focused"))},
            "actions": [],
            "value_present": "value" in props,
            "evidence_class": "observed",
            "confidence": 0.9,
            "source_layer": "cdp",
            "raw_index": i,
            "parent_raw_index": None,
            "cdp_node_id": n.get("nodeId"),
            "ignored": bool(n.get("ignored")),
        })
    return out