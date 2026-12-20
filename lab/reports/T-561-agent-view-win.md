# T-561 — AGENT-VIEW AV-1 narrow Windows UIA collector (PARTIAL)

**Verdict: PARTIAL.** Delivered and offline-verified the pure collector layer (`core/agent_view_win.py`), the
read-only CLI (`bin/agent_view.py`: list-windows/probe/snapshot/diff/metrics/self-test) and 20 tests
(`tests/test_agent_view_win.py`, rc0, 19 ok + 1 skipped). The real UIA capture on the self-made temp window is
NOT verified on this host: `CoCreateInstance(CUIAutomation)` returns `0x80040154 REGDB_E_CLASSNOTREG`,
`CUIAutomation`/`CUIAutomation8` CLSID keys are missing; collector surfaces typed `UIA_UNAVAILABLE` (rc 3) and
fabricates nothing. GUI session exists: Tk temp window was created in a child process and had a real hwnd
(`AgentView AV-1 temp window`) but UIA still unavailable. `list-windows` works read-only (28 visible windows).

Scope honoured (narrowed): one own temp Tk window, single CacheRequest + FindAll(TreeScope_Subtree) in a separate
MTA worker process with kill-timeout (runner tested with a sleeping child -> TIMEOUT_PROVIDER), password masking
(`password_field`, `[password]`, no automation_id/actions, value_present false, raw name/value never kept),
limits ≤500 nodes / ≤64 KiB typed LIMIT_REACHED, offscreen skipped and children re-linked, empty scene -> typed
unknown. `frame = {units: phys_px, dpi}` returned as sidecar next to the frozen v1 snapshot (bounds are UIA
physical px, never silently converted to DIP); pipeline refuses missing/negative frame. Metrics p50/p95 nearest-rank,
bytes_json, token estimate bytes/4 labelled heuristic. No clicks/keys/writes/network; AST gate test passes.

Evidence: unittest.log/unittest-run2.log (Ran 20 tests, OK skipped=1, rc0), cli-probe.log (rc4 UIA_UNAVAILABLE
0x80040154), uia-probe.log (registry + CoCreateInstance 0x80040154, MTA coinit S_OK), smoke-snapshot.log (Tk temp
window hwnd then snapshot rc3 typed UIA_UNAVAILABLE), cli-list-windows.log (rc0, 28 windows), cli-diff.log (rc0),
cli-metrics.log (rc0 fixture re-encode p50 0.104/p95 0.105 ms, 6183 B, 15 nodes), cli-snapshot-hwnd0.log (rc3
WINDOW_NOT_FOUND). Docs: docs/nexus/AGENT-VIEW-R0-WIN.md (PARTIAL statement + next step for full PASS with UIA).

Limitations: real UIA CacheRequest/FindAll vtable traversal not wired/verified here (host lacks registered COM class);
no real-UIA bytes/tokens/latency measured (numbers are fixture re-encode only); no PNG comparison; frame.sidecar is
v0.2-ready while v1 validator stays frozen; no runtime wiring; no owner desktop access beyond read-only enumeration.
