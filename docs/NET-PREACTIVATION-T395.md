# NET-PREACTIVATION-T395 — N-01..N-04 hardening slice (no network activation)

**Status: PASS tested pre-activation hardening slice; ui_impact=no; no live DNS/HTTP/browser execution performed; no new powers; network remains inactive; active prod/root untouched.**

## Implemented

- **New `core/net_security.py`** (policy/pure helpers; importing opens no socket and never copies a profile):
  - **N-01 DNS peer pinning**: `PinnedTarget`, `plan_pinned_target(url, check_url)` uses existing `net_policy.check_url` verified IP list (no second resolve), keeps original `Host`/SNI; `verify_peer(target, peer_ip)` must be in verified set; `PinnedHTTPConnection` / `PinnedHTTPSConnection` connect to the verified IP only and verify actual `getpeername()` (HTTPS SNI = original host); `fetch_pinned(...)` manually follows redirects, re-runs `check_url` + reconnects/re-verifies peer for every Location, clamps `max_bytes`; injectable `check_url`/`connection_factory` for deterministic tests.
  - **N-02 per-run/cell namespace**: `validate_namespace_id`, `session_namespace(state_root, run_id, cell_id)` → `runs/net/sessions/<run>/<cell>/{session.json,net.jsonl}`; `resolve_namespace_identity` requires explicit run_id+cell_id (env `HERNESS_RUN_ID`/`HERNESS_CELL_ID`); IDs reject traversal/slash/empty. `bin/net.py` accepts `--run-id`/`--cell-id` and configures per-run paths; missing ids in helper fail closed with `namespace-required`.
  - **N-03/F-04 browser policy**: `browser_cdp_enabled()` requires explicit `HERNESS_BROWSER_ALLOW_CDP=1`; `validate_isolated_profile` accepts only fresh `herness-browser-*` under temp root and rejects personal Chrome path and shared `C:\111\chrome-cdp`; `create_isolated_profile`/`cleanup_isolated_profile`; `ensure_chrome`/`browser_search.search` default refuse CDP; all profile-copy loops removed from `core/browser_search.py`, `bin/_browser_cdp.py`, `bin/_cdp_live.py`, `bin/browser_chrome.ps1` (now guarded isolated-profile launchers; no `shutil.copy2`/`Copy-Item`, no personal Chrome profile path).
  - **N-04 HTTP policy matrix + clamp**: `HTTP_PATH_MATRIX` explicitly classifies `bin/net.py` (room_network → pinned adapter), `core/webfetch.py` (host_only, not in core-rs KNOWN_TOOLS), `core/browser_search.py` (host_only_owner_cdp); `core/webfetch.py` has `HOST_ONLY=True` and clamps caller `max_bytes` via `clamp_max_bytes` (`MAX_FETCH_BYTES=1_000_000`, F-22); `bin/net.py::fetch` now calls `fetch_pinned` instead of unpinned urllib opener.
- **`tests/t395_net_security_cases.py` 23/23**: pin plan/Host/SNI, actual socket peer mismatch/rebinding both direct and redirect, fake redirect recheck re-resolves + pins each hop, empty DNS fails before connect, policy refusal before connector, max_bytes clamp, namespace distinct/required/traversal, CDP opt-in/temp profile/personal path refusal/no-copy source scans, matrix classification and webfetch unreachable from room core-rs, net.py wiring.

## Evidence (`lab/tasks/T-395-evidence/`)

- `net-security-tests.log` — **23/23 ok**; `py_compile` ok.
- `webfetch-test.log` — **6/6 ok**; `browser-search-test.log` — **6/6 ok**; `net-barrier-test.log` — **PASS** (legacy barrier/fixture path, temp tree).
- `existing-network-tests.log` — pytest unavailable in local Python (`No module named pytest`), so `tests/test_net_policy.py` was not rerun; `net_policy.py` untouched.
- No live network calls in tests: fake connection factory and monkeypatched sockets only.

## Limitations / not claimed

- **N-02 residual**: `bin/net.py` still has the old no-id shared state path when neither `--run-id/--cell-id` nor env identity is supplied; it is retained because the existing net FS barrier test exercises legacy `links/search` without ids and network is inactive. The new namespace helper fails closed, and activation must require run_id+cell_id (or set env); full N-02 closure needs the activation gate to reject the legacy path.
- N-01 adapter tested with deterministic fakes + monkeypatched socket (no real TLS handshake/live DNS); activation/live network remains forbidden; `net_policy` still same policy file.
- N-04 webfetch is classified host-only (not in core-rs `KNOWN_TOOLS`; registry active read/list/search) and max cap enforced; generic host `core/tools.py` legacy `fetch` branch remains host-side. No unified policy for webfetch beyond host-only classification + clamp.
- N-03 scripts still contain Chrome launch paths (guarded explicit opt-in + isolated temp profile), but no browser was launched; cleanup lifecycle helper tested only on temp dir. Personal profile is never read/copied by default.
- No new agents/workers/powers; no activation; ui_impact=no; active prod/root untouched.
