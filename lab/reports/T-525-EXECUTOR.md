# T-525 — opt-in NetworkBridge facade adapter

**Verdict: PASS for the bounded offline integration slice.** `NetworkBridge(..., use_facade=True)` added as an explicit constructor option; default behavior stayed untouched. The facade's existing bridge parameter receives a private validated adapter (`_InnerBridge`) instead of the outer bridge, so `NetworkBridge.handle` is called only once; `capability_check` is called only once before any backend. Private IP-literal host even explicitly allowlisted gets facade `blocked-ip` without backend invocation. Facade success becomes typed bridge response with extraction/cleaning, `data_only:true`, and prefixed `backend`; failures and backend exceptions are non-success. No network/live calls in tests.

## Evidence / commands

| Command | rc | Artifact |
|---|---:|---|
| `python -m unittest tests.test_t525_bridge_facade -v` | 0 | `lab/tasks/T-525-evidence/unittest.log` — 6 tests OK |
| `python -m unittest tests.test_t484_network_bridge -v` | 0 | `lab/tasks/T-525-evidence/bridge-after.log` — 9 tests OK |
| `python -m unittest tests.test_t520_web_search_facade -q` | 0 | `lab/tasks/T-525-evidence/facade-after.log` — 10 tests OK |

Offline regression baselines: `bridge-baseline.log`, `facade-baseline.log`. `docs/NETWORK-BRIDGE-FACADE.md` documents flags/defaults and limits. Initial fixture/recursion wiring iterations had backend lookup and expected-error classification issues; corrected final logs above. `network_bridge_cli.py`, core facade, other callers and runtime defaults were not modified.

## Limitations

No live backend or network I/O. Facade response in bridge envelope carries cleaned text/flags rather than full structured facade `normalized` metadata; callers needing metadata can continue calling facade directly. The in-process adapter is a policy seam, not authenticated identity or a sandbox, and direct backend code still controls its response. No runtime wiring or new permissions.
