# T-395 — Security P1 pre-activation gaps N-01..N-04 (hardening/tests only)

**Status: PASS tested pre-activation hardening slice; ui_impact=no; no live network/browser activation; no new powers; active prod/root untouched.**

## Implemented

- **N-01 DNS peer pinning** — new `core/net_security.py`: `plan_pinned_target` uses `net_policy.check_url` verified IP list, keeps original Host/SNI, pins first verified IP; `verify_peer` rejects any other peer; `PinnedHTTPConnection`/`PinnedHTTPSConnection` connect to pinned IP only (SNI=host, peer=getpeername); `fetch_pinned` manually follows redirects and re-runs `check_url` + reconnect/peer verify every hop with byte cap. `bin/net.py::fetch` now calls `fetch_pinned` (unpinned urllib opener/redirect handler removed).
- **N-02 per-run/cell namespace** — `session_namespace`, `resolve_namespace_identity` (explicit run_id/cell_id via `--run-id/--cell-id` or `HERNESS_RUN_ID/HERNESS_CELL_ID`) → `runs/net/sessions/<run>/<cell>/{session.json,net.jsonl}`; ids validated and missing ids fail closed; distinct run/cell paths tested.
- **N-03/F-04 browser profile/CDP** — `browser_cdp_enabled` requires explicit `HERNESS_BROWSER_ALLOW_CDP=1`; `validate_isolated_profile` only accepts fresh `herness-browser-*` under temp root, rejects personal Chrome path and shared `C:\111\chrome-cdp`; `create_isolated_profile`/`cleanup_isolated_profile`; `browser_search.ensure_chrome`/`search` default refuse; **all profile-copy loops removed** from `core/browser_search.py`, `bin/_browser_cdp.py`, `bin/_cdp_live.py`, `bin/browser_chrome.ps1` (now explicit isolated-profile-only guarded launchers; no `shutil.copy2`/`Copy-Item`, no personal profile references).
- **N-04 HTTP policy matrix + F-22 clamp** — `HTTP_PATH_MATRIX` classifies `bin/net.py` room_network (pinned adapter), `core/webfetch.py` host_only (not in core-rs `KNOWN_TOOLS`, test asserts unreachable from room), `core/browser_search.py` host_only_owner_cdp; `webfetch.HOST_ONLY=True`; `clamp_max_bytes` cap `MAX_FETCH_BYTES=1_000_000` applied in webfetch and net paths.
- **Tests** — `tests/t395_net_security_cases.py` **23/23**: fake DNS/connect pin, Host/SNI, socket peer mismatch/rebinding direct+redirect, redirect recheck per hop, policy refusal before connector, clamp, namespace isolation/validation, CDP opt-in/temp profile/personal refusal/no-copy source scans, matrix/unreachable from room, net wiring. Existing standalone `test_webfetch.py` 6/6, `test_browser_search.py` 6/6, `test_net_fs_write_barrier.py` PASS (temp fixture); `py_compile` ok. Pytest unavailable locally (`No module named pytest`), so `test_net_policy.py` not rerun; `net_policy.py` untouched.

## Evidence (`lab/tasks/T-395-evidence/`)

`net-security-tests.log`, `webfetch-test.log`, `browser-search-test.log`, `net-barrier-test.log`, `existing-network-tests.log`; docs `docs/NET-PREACTIVATION-T395.md`.

## Limitations

- N-02 residual: legacy no-id shared `runs/net` path remains in `bin/net.py` when no env/flag identity is supplied (retained for existing barrier fixture/legacy local CLI; network inactive). Helper fails closed; activation gate must require run_id+cell_id and reject legacy path.
- N-01 tests are deterministic fakes/monkeypatched sockets; no live DNS/TLS/HTTP; no activation/network permission.
- N-04: webfetch classified host-only + max_bytes clamp; no full shared pinned adapter for host-side webfetch; generic `core/tools.py` legacy `fetch` branch remains host-side; room core-rs has no fetch/webfetch tool.
- N-03: Chrome launch code remains guarded by explicit opt-in + fresh isolated temp profile; no browser launched/tested live; cleanup helper tested temp only; no personal profile copy remains.
- No new agents/workers/powers; network still inactive; ui_impact=no; active prod/root untouched.
