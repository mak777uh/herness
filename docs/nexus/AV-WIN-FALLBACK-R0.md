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

## T-597 investigation — why Tk children have empty Win32 text (measured 2026-12-20)
Experiment `lab/tasks/T-597-evidence/tk_probe.py` / `tk_probe.json` (Tk 8.6.15 / Tcl 8.6,
`TkTopLevel` + `tk.Button("Save")` + `tk.Entry("typed-value")` + `tk.Label("Status label")`):
* Tk's own state has the texts (`cget("text")` = "Save"/"Status label", `Entry.get()` =
  "typed-value"); `winfo_class` Button/Entry/Label and their HWNDs exist.
* Win32 side: the toplevel `TkTopLevel` has the caption "av-tk-probe" in `GetWindowTextW` and
  `WM_GETTEXT` (11 chars, length 11).
* **Every child** — `TkChild`, `TkChild`, a **`Static` class**, `Button` — returns
  `GetWindowTextW` 0 chars, `WM_GETTEXT` 0 chars (`SendMessageTimeoutW` ok=True, 0) and
  `WM_GETTEXTLENGTH` 0 — including the child whose class is named `Static` (so the class name is
  misleading; it is a Tk-managed child with no Win32 window text) and the child of class `Button`
  (no caption, `GetDlgCtrlID` 0). Cross-process probe (`xproc_probe.log`, a second Python Tk
  process, 4 children in that run): same picture — only the toplevel caption "av-tk-xproc",
  all children empty; no Win32 clipboard text was available from that process.
* Conclusion: Tk keeps widget labels/values in Tcl objects (and paints them inside its own
  child HWNDs); the Win32 child text APIs have nothing to read. There is **no** UIA-less Win32
  message that returns Tk widget text: the toplevel `WM_GETTEXT` only yields the title, and the
  clipboard only holds text if the Tk application itself copies it there (our probe: Tk-side
  `clipboard_append("clip-probe")` appears on the Tk clipboard; another process's Win32
  `CF_UNICODETEXT` read saw nothing). In-process Tcl introspection (`widget.cget("text")`) works
  only inside the target application — not a fallback for an external reader.
* Therefore for an external reader the Win32 fallback gives degraded structure/rects for Tk
  (class names, rectangles) and never widget text; reading Tk labels requires rendering + OCR
  (PrintWindow capture → T-596 research) or the app cooperating (accessibility, clipboard, files).
* Tests: `tests/test_agent_view_win_fallback_tk.py` (2 methods) asserts Tk toplevel caption
  readable, all Tk children empty via the three APIs, Tk state in-process only, and that a native
  `STATIC` child with caption "Alpha" is still read by the same fallback while an empty child
  stays empty; `tests/test_agent_view_win_fallback.py` (9 methods) still passes.
