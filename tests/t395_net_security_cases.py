"""T-395: N-01..N-04 pre-activation security contracts (no live network)."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import net_security  # noqa: E402
from core.net_security import (  # noqa: E402
    MAX_FETCH_BYTES, NetSecurityError, PinnedHTTPConnection, PinnedHTTPSConnection,
    browser_cdp_enabled, clamp_max_bytes, cleanup_isolated_profile,
    create_isolated_profile, fetch_pinned, http_policy_matrix,
    plan_pinned_target, resolve_namespace_identity, session_namespace,
    validate_isolated_profile, validate_namespace_id, verify_peer,
)

CASES = []


def check(name, ok):
    CASES.append((name, bool(ok)))


def raises(fn, code=None):
    try:
        fn()
    except NetSecurityError as error:
        return code is None or error.code == code
    return False


# 1. N-01 resolve -> verified IP pin, Host/SNI unchanged.
def resolver(mapping):
    calls = []

    def check_url(url):
        calls.append(url)
        return mapping(url)

    return check_url, calls


check_url, calls = resolver(lambda u: ["203.0.113.10", "203.0.113.11"])
target = plan_pinned_target("https://example.com/a?b=1", check_url)
check("N-01 plan pins first verified IP, keeps Host/SNI/port",
      target.pinned_ip == "203.0.113.10" and target.resolved_ips == ("203.0.113.10", "203.0.113.11")
      and target.host_header == "example.com" and target.sni_host == "example.com"
      and target.port == 443 and calls == ["https://example.com/a?b=1"])
check("N-01 peer in verified set accepted, other IP refused",
      verify_peer(target, "203.0.113.11") == "203.0.113.11"
      and raises(lambda: verify_peer(target, "198.51.100.9"), "peer-mismatch"))
check("N-01 empty DNS set fails closed with no connection", raises(
    lambda: plan_pinned_target("https://example.com/", lambda u: []), "dns-empty"))

# 2. Pinned socket creation: creates connection to IP, TLS SNI is original host,
#    and the actual peer is verified. Monkeypatch socket only (no network).
class FakeSock:
    def __init__(self, peer):
        self.peer = peer
        self.closed = False
        self.timeout = None

    def getpeername(self):
        return (self.peer, 443)

    def settimeout(self, value):
        self.timeout = value

    def close(self):
        self.closed = True


class FakeSSL:
    def __init__(self, result_sock):
        self.result_sock = result_sock
        self.server_hostnames = []

    def wrap_socket(self, raw, server_hostname=None):
        self.server_hostnames.append(server_hostname)
        self.raw = raw
        return self.result_sock


orig_create = net_security.socket.create_connection
made = []


def fake_create(address, timeout=None):
    made.append((address, timeout))
    return FakeSock("203.0.113.10")


net_security.socket.create_connection = fake_create
try:
    result_sock = FakeSock("203.0.113.10")
    ssl_ctx = FakeSSL(result_sock)
    conn = PinnedHTTPSConnection(target, timeout=5.0, context=ssl_ctx)
    conn.connect()
    check("N-01 HTTPS connects to pinned IP, SNI=hostname, peer verified",
          made[-1][0] == ("203.0.113.10", 443)
          and ssl_ctx.server_hostnames == ["example.com"]
          and conn.sock is result_sock)
    # wrong peer is rejected and socket closed
    made.clear()
    wrong_sock = FakeSock("198.51.100.77")
    wrong_ssl = FakeSSL(wrong_sock)
    bad_conn = PinnedHTTPSConnection(target, timeout=5.0, context=wrong_ssl)
    try:
        bad_conn.connect()
        bad_ok = False
    except NetSecurityError as error:
        bad_ok = error.code == "peer-mismatch"
    check("N-01 actual peer mismatch rejected (rebinding check-connect)",
          bad_ok and wrong_sock.closed and made[-1][0] == ("203.0.113.10", 443))
    # plain HTTP pinned connection uses IP not hostname
    made.clear()
    http_conn = PinnedHTTPConnection(target, timeout=5.0)
    http_conn.connect()
    check("N-01 HTTP pinned socket targets verified IP, not hostname",
          made[-1][0] == ("203.0.113.10", 443) and http_conn.sock.peer == "203.0.113.10")
finally:
    net_security.socket.create_connection = orig_create


# 3. Fake pinned fetch + redirect rechecks every hop and Host header.
class FakeResponse:
    def __init__(self, status, body=b"", location=None, content_type="text/plain; charset=utf-8"):
        self.status = status
        self.body = body
        self.location = location
        self.content_type = content_type
        self.marker = None

    def getheader(self, name):
        if name.lower() == "location":
            return self.location
        if name.lower() == "content-type":
            return self.content_type
        return None

    def read(self, limit):
        return self.body[:limit]


class FakeConn:
    def __init__(self, target, response, peer_ip):
        self.target = target
        self.response = response
        self.peer_ip = peer_ip
        self.headers = {}
        self.closed = False

    def request(self, method, path, body=None, headers=None):
        self.headers = headers or {}
        self.method = method
        self.path = path

    def getresponse(self):
        return self.response

    def close(self):
        self.closed = True


def mapping_resolver(url):
    if "b.example" in url:
        return ["203.0.113.20"]
    return ["203.0.113.10"]


check_url2, check_calls2 = resolver(mapping_resolver)
made_targets = []


def factory(target, timeout, context):
    if "b.example" in target.url:
        response = FakeResponse(200, b"second page")
    else:
        response = FakeResponse(302, location="https://b.example/next?q=1")
    made_targets.append(target)
    return FakeConn(target, response, target.pinned_ip)


result = fetch_pinned("https://a.example/start", check_url=check_url2,
                      connection_factory=factory, max_bytes=1000, timeout=3.0)
check("N-01 redirect: check every hop, connect to each verified pin, Host original",
      len(check_calls2) == 2 and [t.pinned_ip for t in made_targets] == ["203.0.113.10", "203.0.113.20"]
      and [t.host_header for t in made_targets] == ["a.example", "b.example"]
      and result.url == "https://b.example/next?q=1" and result.status == 200
      and result.text == "second page" and result.bytes_read == len(b"second page"))

# Redirect to a new host re-resolves; a fake peer mismatch on that hop is refused.
made_targets.clear()
bad_calls = []


def bad_factory(target, timeout, context):
    response = FakeResponse(302, location="https://b.example/next")
    if "b.example" in target.url:
        return FakeConn(target, response, "198.51.100.77")
    return FakeConn(target, response, target.pinned_ip)


try:
    fetch_pinned("https://a.example/start", check_url=check_url2,
                 connection_factory=bad_factory, max_bytes=1000, timeout=3.0)
    rebind_ok = False
except NetSecurityError as error:
    rebind_ok = error.code == "peer-mismatch"
check("N-01 redirect peer mismatch refused (rebinding between hops)", rebind_ok)

# Policy refusal before any connector call.
def refused_check(url):
    raise NetSecurityError("refused-test", "blocked by policy")


called = []
try:
    fetch_pinned("https://blocked.example/", check_url=refused_check,
                 connection_factory=lambda *a: called.append(1), max_bytes=10)
    refused_ok = False
except NetSecurityError as error:
    refused_ok = error.code == "refused-test"
check("N-01 policy refusal happens before connector", refused_ok and not called)

# Byte cap clamp (F-22 / N-04).
check("N-04/F-22 max_bytes clamp (webfetch and net paths)",
      clamp_max_bytes(10**9) == MAX_FETCH_BYTES and MAX_FETCH_BYTES == 1_000_000
      and clamp_max_bytes(50) == 50 and clamp_max_bytes(-1) == 200_000)

# 4. N-02 per-run/cell namespace distinct, missing/traversal fail closed.
ns1 = session_namespace("runs/net", "run-a", "cell-one")
ns2 = session_namespace("runs/net", "run-b", "cell-one")
ns3 = session_namespace("runs/net", "run-a", "cell-two")
check("N-02 per-run/cell session paths are distinct and namespaced",
      ns1["session"] != ns2["session"] and ns1["session"] != ns3["session"]
      and ns1["journal"] != ns2["journal"]
      and ns1["session"] == Path("runs/net/sessions/run-a/cell-one/session.json")
      and ns1["journal"] == Path("runs/net/sessions/run-a/cell-one/net.jsonl")
      and ns1["scope"] == "run-a/cell-one")
check("N-02 missing/invalid namespace ids fail closed",
      raises(lambda: resolve_namespace_identity(environ={}), "namespace-required")
      and raises(lambda: resolve_namespace_identity("run-a", None, environ={}), "namespace-required")
      and raises(lambda: validate_namespace_id("../escape", name="run_id"), "namespace-id")
      and raises(lambda: validate_namespace_id("a/b", name="run_id"), "namespace-id")
      and raises(lambda: validate_namespace_id("..", name="run_id"), "namespace-id"))
run, cell = resolve_namespace_identity(None, None, environ={"HERNESS_RUN_ID": "run-x", "HERNESS_CELL_ID": "main"})
check("N-02 explicit env identity resolves, no shared fallback", (run, cell) == ("run-x", "main"))

# 5. N-03/F-04 browser policy: no personal copy; explicit opt-in; isolated temp profile.
check("N-03 CDP opt-in default off, explicit env enables",
      not browser_cdp_enabled({}) and browser_cdp_enabled({"HERNESS_BROWSER_ALLOW_CDP": "1"})
      and not browser_cdp_enabled({"HERNESS_BROWSER_ALLOW_CDP": "true"}))
with tempfile.TemporaryDirectory(prefix="t395-") as td:
    profile = create_isolated_profile(td)
    check("N-03 isolated temp profile validates under temp root",
          profile.name.startswith("herness-browser-")
          and validate_isolated_profile(profile, temp_root=td) == profile.resolve())
    (profile / "Cookies").write_text("x", encoding="utf-8")
    check("N-03 cleanup removes isolated profile without touching personal source",
          cleanup_isolated_profile(profile, temp_root=td) and not profile.exists())
    check("N-03 personal/shared profile paths refused",
          raises(lambda: validate_isolated_profile(
              Path.home() / "AppData/Local/Google/Chrome/User Data", temp_root=td),
              "profile-not-isolated")
          and raises(lambda: validate_isolated_profile(r"C:\111\chrome-cdp", temp_root=td),
                     "profile-not-isolated")
          and raises(lambda: validate_isolated_profile(Path(td) / "other", temp_root=td),
                     "profile-not-isolated"))

browser_src = (ROOT / "core" / "browser_search.py").read_text(encoding="utf-8")
cdp_src = (ROOT / "bin" / "_browser_cdp.py").read_text(encoding="utf-8")
live_src = (ROOT / "bin" / "_cdp_live.py").read_text(encoding="utf-8")
ps_src = (ROOT / "bin" / "browser_chrome.ps1").read_text(encoding="utf-8")
check("N-03 browser helpers contain no personal-profile copy code",
      "shutil.copy2" not in browser_src and "shutil.copy2" not in cdp_src
      and "shutil.copy2" not in live_src and "Copy-Item" not in ps_src
      and "PROFILE_SRC" not in browser_src and "PROFILE_DST" not in browser_src
      and "Login Data" not in browser_src and "Login Data" not in cdp_src
      and "Login Data" not in live_src and "Login Data" not in ps_src
      and "Default/Network/Cookies" not in browser_src
      and "Default/Network/Cookies" not in live_src and "Default/Network/Cookies" not in ps_src
      and not hasattr(__import__("core.browser_search", fromlist=["x"]), "PROFILE_DST"))

from core import browser_search  # noqa: E402
check("N-03 ensure_chrome default refuses without opt-in/profile (no launch/copy)",
      browser_search.ensure_chrome(port=1, timeout=0.01)[0] is False
      and "opt-in" in browser_search.ensure_chrome(port=1, timeout=0.01)[1].lower())
check("N-03/F-04 browser search default refuses CDP until explicit opt-in",
      browser_search.search("x").kind == "error"
      and "opt-in" in browser_search.search("x").note.lower())

# 6. N-04 matrix: every path classified; webfetch is host-only and not in room tools.
matrix = http_policy_matrix()
rows = {row["path"]: row for row in matrix}
check("N-04 HTTP matrix lists net/webfetch/browser paths and enforcement",
      set(rows) == {"bin/net.py", "core/webfetch.py", "core/browser_search.py"}
      and rows["core/webfetch.py"]["surface"] == "host_only"
      and rows["core/webfetch.py"]["room_reachable"] is False
      and rows["bin/net.py"]["room_reachable"] is True
      and any("fetch_pinned" in item for item in rows["bin/net.py"]["enforcement"]))
room_loop = (ROOT / "core-rs" / "src" / "loopmod.rs").read_text(encoding="utf-8")
check("N-04 webfetch host-only unreachable from room core-rs KNOWN_TOOLS",
      '"webfetch"' not in room_loop and '"fetch"' not in room_loop
      and getattr(__import__("core.webfetch", fromlist=["x"]), "HOST_ONLY") is True)
net_src = (ROOT / "bin" / "net.py").read_text(encoding="utf-8")
check("N-01/N-02 net.py wired to pinned adapter and namespaced flags",
      "fetch_pinned" in net_src and "urllib.request" not in net_src
      and "session_namespace" in net_src and "--run-id" in net_src
      and "HERNESS_RUN_ID" in net_src)

failed = sum(1 for _, ok in CASES if not ok)
for name, ok in CASES:
    print(f"[{'ok' if ok else 'FAIL'}] {name}")
print(f"\nT-395 net security: {len(CASES)-failed}/{len(CASES)} ok; провалов: {failed}")
raise SystemExit(0 if failed == 0 else 1)
