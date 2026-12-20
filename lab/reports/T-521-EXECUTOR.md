# T-521 — opt-in network bridge CLI (bounded slice)

**Verdict: PASS for the opt-in CLI and deterministic offline controls.** `core/network_bridge.py` was not modified; no live fetch was sent, no runtime wiring, credentials, GUI, or permission was added. `bin/network_bridge_cli.py` wraps the existing bridge with `--allow-host` (repeatable exact hosts), `--url`, `--agent-id`, `--task-id`, `--capability network.fetch`, `--max-bytes`, `--timeout`, `--allow-live`, `--stub-json`, and `--json`.

Defaults refuse with rc=2 typed `live-disabled` before constructing the bridge unless **both** `--allow-live` and `HERNESS_WEB_SMOKE=1` are present. Explicit fixture mode loads a JSONL fake response file and never falls back to HTTP. Exit 0 is a successful bridge response (truncation stays explicit); 1 = bridge refusal/backend error; 2 = live disabled or invalid fixture. Docs: `docs/NETWORK-BRIDGE-CLI.md`.

## Evidence (rm-relative path under repository root)

- `python bin/network_bridge_cli.py --allow-host docs.example --url https://docs.example/page --agent-id agent-1 --task-id T-1 --capability network.fetch --max-bytes 200000 --json` → rc=2 in `lab/tasks/T-521-evidence/default-refusal.log`, JSON `ok:false`, `error_kind:live-disabled`.
- `python -m unittest tests.test_network_bridge_cli -v` → **7 tests OK rc=0**, `lab/tasks/T-521-evidence/unittest.log`. Covers default/env gates, injected backend, fixture adapter with HTTP backend patched to raise, exact-host/wildcard mismatch, empty allowlist, capability/URL refusals, bad/missing fixture, truncation, JSON output, and error propagation.
- `python -m unittest tests.test_t484_network_bridge -v` → **9 tests OK rc=0**, `lab/tasks/T-521-evidence/bridge-regression.log`.

## Limitations / not claimed

No real network fetch or live socket attempt in tests; no capability LeaseTable identity binding (agent/task strings are informational, as in core bridge); no retry/egress policy extension, response logging, or network service runtime wiring. CLI fixture mode is for deterministic test transport; this slice does not implement MCP/browser backend or production activation. Initial unit-test invocation had fixture-helper errors, corrected in the same development cycle; final logs above are after correction.
