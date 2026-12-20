# AGENT-VIEW AV-1 (R0-WIN) — narrow Windows UIA collector for ONE own temp window

**Status: PARTIAL — pure helpers tested and CLI reads windows on this host, but the UIA
capture is not available here.** `CUIAutomation` COM class is not registered on this
Windows image (`CoCreateInstance` → `0x80040154 REGDB_E_CLASSNOTREG`), so the collector
returns typed `UIA_UNAVAILABLE` and no tree is fabricated. Scope narrowed per owner/lead:
one self-made temp Tk window, one UIA CacheRequest + single `FindAll(TreeScope_Subtree)` in
a separate MTA worker process with kill-timeout; no multi-provider driver, no clicks/keys/
writes/network/secrets, no capture/input backend.

## Files

| File | Role |
| --- | --- |
| `core/agent_view_win.py` | pure raw-UIA mapping (`raw_uia_to_node`, `filter_and_link`, `build_raw_tree`), `make_snapshot_from_raw`, COM availability probe (`create_uia`, `probe_uia`), MTA worker runner (`run_uia_worker`, `capture_uia`), metrics (`percentile`, `metrics_from_timings`, `estimate_tokens`); ctypes/COM only, stdlib. |
| `bin/agent_view.py` | CLI: `list-windows`, `probe`, `snapshot --window active | --hwnd N [--detail auto] [--out F] [--ttl-ms] [--timeout-ms]`, `diff --prev A --cur B`, `metrics --file F [--repeat 3]`, `self-test [--hold-ms]`. Typed JSON errors on stdout, human line on stderr, non-zero rc. |
| `tests/test_agent_view_win.py` | 20 offline unittest methods (20 ran: 19 pass + 1 optional Windows smoke skipped honestly when UIA unavailable). |

## Contract

* **Frame units.** The snapshot carries `frame = {"units": "phys_px", "dpi": <int>}` as a
  sidecar next to the frozen `herness.agent-view.v1` envelope: `make_snapshot_from_raw`
  returns `{"snapshot": <v1 snapshot>, "frame": {...}}`. Node `bounds` are the UIA
  `BoundingRectangle` in **physical pixels** — never converted to DIP silently (a future
  v0.2 field can carry DIP = px×96/dpi explicitly). `frame` is required input to the
  pipeline; a snapshot missing `units: phys_px` or a positive int `dpi` is refused with
  `SCHEMA_INVALID`.
* **Masking.** UIA `IsPassword` elements become kind `password_field`, name `[password]`,
  no `automation_id`, `actions=[]`, `value_present=false`, `state.password=true`; the raw
  `name`/`value`/`automation_id` are discarded in the collector before snapshot creation
  (canary never reaches payload). Non-password fields keep only `value_present` (bool).
* **Limits.** ≤500 visible nodes (`LIMIT_REACHED` from `filter_and_link`), ≤64 KiB
  canonical JSON (`LIMIT_REACHED` from the pipeline/AV-0 validator). Offscreen nodes are
  skipped by default; children of a skipped parent are re-attached to the nearest kept
  ancestor. Empty scene → typed `unknowns` entry, no invented nodes.
* **Actions** come only from cached pattern-availability flags (`invoke`, `toggle`,
  `select`, `expand_collapse`, `scroll`, `value`, `set_value`; `set_value` dropped for
  read-only fields). No LegacyIAccessible, no `Invoke()`/`SetValue()` calls.
* **MTA worker + kill-timeout.** `run_uia_worker(request, helper_argv=..., timeout_ms)`
  starts a child process (`[sys.executable, -B, -m, core.agent_view_win, --worker]` by
  default), feeds the JSON request, parses the last JSON line; on timeout the child is
  killed and `ProviderTimeout(TIMEOUT_PROVIDER)` raised (tested with a sleeping child).
* **Typed codes:** `UIA_UNAVAILABLE`, `WINDOW_NOT_FOUND`, `LIMIT_REACHED`,
  `TIMEOUT_PROVIDER`, `SCHEMA_INVALID`.

## What was measured on this host (2026-12-20)

| Check | Result |
| --- | --- |
| `bin/agent_view.py probe` | rc 4, `{"available": false, "error": "UIA_UNAVAILABLE", "hresult": "0x80040154", "clsid": "FF48DBA4-60EF-4201-AA87-540905B7C0D2"}` (`cli-probe.log`). |
| Registry / COM probe (`uia_probe.py`) | `CoInitializeEx(MTA)` = S_OK; `CUIAutomation` and `CUIAutomation8` CLSID keys missing; `CoCreateInstance` = `0x80040154`, pointer null (`uia-probe.log`). |
| `bin/agent_view.py self-test` + `snapshot --hwnd` | one Tk temp window created in a child process (`AgentView AV-1 temp window`, real hwnd), snapshot rc 3 with typed `UIA_UNAVAILABLE` `0x80040154`; window killed afterwards (`smoke-snapshot.log`). |
| `bin/agent_view.py list-windows` | rc 0, 28 visible top-level windows with hwnd/pid/title/rect (`cli-list-windows.log`) — read-only enumeration works. |
| `bin/agent_view.py diff` on synthetic fixtures | rc 0, deltas `appeared, value_changed, enabled_changed, gone, appeared, moved, focus` (`cli-diff.log`). |
| `bin/agent_view.py metrics` on a fixture | rc 0, 3 repeat timings p50 0.104 ms / p95 0.105 ms, 6183 bytes, 15 nodes, token estimate bytes/4 heuristic (`cli-metrics.log`). |
| `python -B -m unittest tests.test_agent_view_win -v` | Ran 20 tests: 19 OK + 1 optional smoke skipped (typed `UIA_UNAVAILABLE`, no fabricated tree) (`unittest.log`). |

**PARTIAL statement.** The Windows UIA capture path (CacheRequest + FindAll on the temp
window, measured bytes/tokens/p50-p95 of a *real* UIA snapshot) is NOT verified on this
host: `IUIAutomation` cannot be created because the COM class is not registered here.
The metric numbers above are for the fixture snapshot re-encoding, not real UIA latency.
The pure mapping/filter/masking/limit/metrics/worker-timeout layers and CLI window
enumeration are verified. No screenshot/PNG bytes comparison was done (no real snapshot).

## Next step for a full PASS (needs a host with UIA COM registered)

In the `--worker` process after `create_uia()`: instantiate `IUIAutomationCacheRequest`
(`AddProperty` for `CACHE_PROPERTIES`, `AddPattern` for the eight pattern ids), call
`ElementFromHandle(hwnd)` then one `FindAll(TreeScope_Subtree=7, condition)` with
`BuildCache`-equivalent `SetCacheRequest` before the call, read cached properties and
`Is*PatternAvailable` bools into the raw-node dict shape consumed by
`raw_uia_to_node`, and return `{"ok": true, "raw_nodes": [...], "frame": {...}}`. The
remaining pipeline (masking, limits, snapshot, metrics, CLI) is already wired and tested
offline. The vtable/IDispatch glue must be checked against the Windows SDK headers on
that host before use.
