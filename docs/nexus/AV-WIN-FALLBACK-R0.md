# AV-WIN-FALLBACK-R0 — honest read-only Win32 fallback panel reader (T-593)

**Status: P1 code, ctypes-only, read-only; NOT UIA and not an Agent-View scene.** On this host
`CUIAutomation` is not registered (`REGDB_E_CLASSNOTREG`), so UIA capture is unavailable
(see AV-R3-BASELINE-AUDIT.md). `core/agent_view_win_fallback.py` is the degraded fallback: it
enumerates child *HWND* windows of a chosen window and reads their Win32 facts without any
click, input, write or blocking SendMessage.

## API (pure ctypes, no pip)
* `read_win32(hwnd, limit=512)` → `{schema: "agentview.win32-fallback.v1", source_layer: "win32",
  degraded: True, evidence_class: "degraded", is_uia: False, is_agent_view_scene: False, hwnd,
  window{hwnd,text,class_name,rect}, children[{hwnd,text,class_name,rect[x,y,w,h] physical px,
  visible,enabled,source_layer}], children_count, panel_children_absent, note}`.
* Calls: `EnumChildWindows`, `GetClassNameW`, `GetWindowTextW` into a pre-sized bounded buffer
  (plain read, no `SendMessage`/`PostMessage` anywhere), `GetWindowRect`, `IsWindowVisible`,
  `IsWindowEnabled`, `IsWindow`. Text bounded by `TEXT_LIMIT=4096`, children bounded by `limit`.
* `enum_child_hwnds(hwnd, limit)`; `win32_child_info(hwnd)`; `is_window(hwnd)` (False instead of
  raising on non-Windows).
* Typed errors `Win32FallbackError(code, …)`: `WINDOW_NOT_FOUND` (hwnd 0 / non-existent / destroyed
  / bad type), `UNAVAILABLE` (non-Windows platform or a Win32 call failing).
* Pure helpers for offline tests: `make_snapshot_from_children(hwnd, children)` (labels + the
  "Tk widgets have no child HWND" note when empty), `summarise(info)`, `percentiles(values,
  points=(50,95))` (nearest rank), `measure_runs(fn, runs=20)` → `{runs, p50_ms, p95_ms, min_ms,
  max_ms, last}`.

## Measured on this host (lab/tasks/T-593-evidence/win32_fallback_measure.json)
Own temp Tk window (`ttk.Button("Save")` + `Entry`, Python 3.13.15 / Tk): top-level class
`TkTopLevel`, title `av-fallback-test`; **Win32 enumerated 3 child HWNDs** (`TkChild`, `TkChild`,
`Button` — this Tk build wraps widgets in real HWNDs) but `GetWindowTextW` (and a bounded
`WM_GETTEXT` probe) returns **empty text** for every one of them: Tk keeps the widget labels in
its own Tcl state. So the fallback sees bare child HWND structure and rectangles, never the
widget text → usable only as a labelled degraded hint; on older Tk builds with a single HWND the
child list is simply empty (`panel_children_absent: True`). Read-only: window stayed alive and
readable after 20 runs. Timing over 20 runs: p50 0.107 ms, p95 0.158 ms (temp Tk window);
p50 0.109 ms, p95 16.3 ms (native window below).

Own native Win32 popup (created with `CreateWindowExW` in the same process, two plain `STATIC`
children "Alpha"/"Beta"): `children_count 2`, texts `Alpha`/`Beta`, class `Static`, rects, visible
True, enabled bool — the fallback works on real HWND controls. After destroying the window it
returns `WINDOW_NOT_FOUND`.

## Tests (`tests/test_agent_view_win_fallback.py`, 9 methods OK twice)
Offline pure helpers: labels/degraded flags, empty → `panel_children_absent` with honest note,
summarise, percentiles (nearest rank, bounds), measure_runs stats, typed error shape. Host
(Windows): invalid hwnds → typed WINDOW_NOT_FOUND, non-integer hwnd typed, own temp Tk window
children count in (0, 3) with empty texts and rects, p50/p95 over 20 runs < 200 ms, destroyed
window → WINDOW_NOT_FOUND; own native Win32 window with two Static children read with text,
class, rect, flags; limit honoured; 20-run timings.

## Limits
Not a UIA replacement: no AutomationIds, patterns, names beyond Win32 text, no Tk/GTK/Qt-drawn
widget text, no cross-process blocking protection beyond plain reads, no DPI awareness
adjustment (rects are physical per API). It is a read-only degraded fallback with explicit labels
and should be presented to agents as `source_layer="win32"`, `degraded=True`, never as observed
UIA evidence.
