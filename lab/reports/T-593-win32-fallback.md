# T-593 AV-UIA-FALLBACK — honest read-only Win32 fallback panel reader (PASS)

**Verdict: PASS (degraded fallback, ctypes only, read-only, NOT UIA).** `core/agent_view_win_fallback.py`:
`read_win32(hwnd)` enumerates child HWNDs (`EnumChildWindows`) and reads text (`GetWindowTextW`,
bounded, no SendMessage), class name, rect (physical px), visible/enabled flags; output is labelled
`source_layer="win32"`, `degraded=True`, `evidence_class="degraded"`, `is_uia=False`. Typed errors
`WINDOW_NOT_FOUND` (invalid/destroyed hwnd) and `UNAVAILABLE` (non-Windows / Win32 call failure).
Pure helpers `make_snapshot_from_children`, `summarise`, `percentiles`, `measure_runs`.

Measured on this host: own temp Tk window → 3 child HWNDs enumerated (`TkChild`, `TkChild`,
`Button`) but all `GetWindowTextW` texts empty (Tk keeps labels in Tcl state) → degraded
structure only; 20-run p50 0.107 ms / p95 0.158 ms. Own native Win32 popup with two STATIC children
("Alpha"/"Beta") → children_count 2 with texts, class Static, rects, visible True, enabled bool;
20-run p50 0.109 ms / p95 16.3 ms. Destroyed windows → WINDOW_NOT_FOUND. Evidence:
lab/tasks/T-593-evidence/win32_fallback_measure.json.

Tests: `python -B -m unittest tests.test_agent_view_win_fallback -v` → Ran 9 tests OK rc0 twice
(lab/tasks/T-593-evidence/unittest.log, unittest-run2.log). Docs: docs/nexus/AV-WIN-FALLBACK-R0.md.

Limitations: not a UIA replacement — no AutomationIds/patterns, no Tk/Qt/GTK widget text, rects
are raw physical pixels; result must be presented as degraded, never as observed UIA evidence.
Note: on this Tk build widgets appear as child HWNDs with empty text rather than zero children;
tests accept both 0 and 3 and assert the honest label.
