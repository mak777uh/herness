# AV-UIA-NATIVE-R0 — managed .NET UI Automation probe of our own WinForms window (T-604)

**Status: P1 code, read-only; a REAL UIA channel for native Win32/WinForms controls on this host,
where the COM `CUIAutomation` class is not registered.** `tools/av_uia_native_probe.ps1` runs a child
Windows PowerShell `-STA` process that creates a disposable WinForms `Form` (title "AV UIA native
probe") with `Label` "Export saved. Invoice 2026.", `Button` "Save" and `TextBox` "typed-value",
announces `{"hwnd","pid","title",…}` on stdout and then — in the same process — opens
`[System.Windows.Automation.AutomationElement]::FromHandle(hwnd)` and walks the CONTROL view
(`ControlViewWalker`) to depth 6 / 400 nodes. For every element it reads Name, ControlType
(programmatic + short), AutomationId, ClassName, IsEnabled, IsOffscreen, IsKeyboardFocusable,
BoundingRectangle (physical px) and supported patterns (Invoke: available; Value: IsReadOnly +
ValuePattern.Current.Value — read only). **No pattern action is invoked** (no Invoke/SetValue/SetFocus,
no input, no external window touched); the form closes after the read.

Commands:
```
powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File tools\av_uia_native_probe.ps1 [-OutDir <dir>]
python -B tools/av_uia_tree.py <findings.json>      # summary
```
Output JSON (`agentview.uia-native-probe.v1`): `{ok, state: READY|UIA_UNAVAILABLE|PROBE_FAILED,
source_layer:"uia", method, nodes[{index,parent_index,depth,role,control_type,name,automation_id,
class_name,enabled,offscreen,keyboard_focusable,bounds[x,y,w,h],patterns[{kind,available?,is_read_only?}],
value?,source_layer}], window{hwnd,pid,title,expected,read_in_process}, counts{total,named,by_role},
timings{read_ms}, read_only:true, error?}`. Exit 0 for READY, 2 for UIA unavailable/failure.

## Measured on this host (2026-12-20, lab/tasks/T-604-evidence/uia-native-findings.json)
`ok=true, state=READY`, read in-process in ~200 ms (per run), counts total 4 / named 4, by_role
{Window:1, Pane:3}:
| # | role | Name | AutomationId | ClassName | bounds | enabled/offscreen |
| 0 | Window | AV UIA native probe | (empty) | WindowsForms10.Window.8… | [60,60,520,260] | True / False |
| 1 | Pane | Export saved. Invoice 2026. | 542379366 | WindowsForms10.STATIC… | [88,115,235,31] | True / False |
| 2 | Pane | Save | 413139116 | WindowsForms10.BUTTON… | [88,161,120,34] | True / False |
| 3 | Pane | typed-value | 72362858 | WindowsForms10.EDIT… | [88,211,240,20] | True / False |
So on this host's .NET Framework UIA (ControlView), the WinForms children are reported as `Pane`
elements with their **names** readable (label text, button "Save", textbox value "typed-value"),
AutomaticIds numeric, ClassName reflects button/edit/static, rectangles and flags present; no
Invoke/Value patterns were exposed through the Pane, so pattern-action automation is NOT available
here. The names are the useful evidence; the probe never invokes anything.

## Pure parser `tools/av_uia_tree.py` (stdlib)
`parse_findings(doc)` / `load(path)` → `agentview.uia-tree.v1`: `nodes` normalised to
`{id:"uia-N", index, parent_index, parent_id, depth, role (agent-view style: button/edit/text/pane/
window/checkbox/…), role_raw, control_type, name, automation_id, class_name, bounds, enabled,
enabled_known, offscreen, keyboard_focusable, patterns, pattern_kinds, value?, source_layer:"uia"}`,
`named_nodes`, `counts`, `warnings`, `ok/state/error`, `window`, `timings`. Helpers `find_named`,
`has_named`, `control_has_pattern`, `summary`, `dumps`, `agent_role`. Malformed nodes are skipped or
warned (`warnings[]`), never silently fabricated; an UIA-unavailable document is preserved with
ok False/empty nodes; a foreign schema raises ValueError. The parser marks `degraded: false`
(real UIA evidence), unlike the Win32 fallback/OCR layers.

## Tests (`tests/test_av_uia_tree.py`, 11 methods OK twice)
Synthetic documents: normalisation/roles/parents/patterns/value, find/has (exact vs substring),
schema validation, role mapping, unavailable document, malformed nodes, pattern normalisation,
summary/determinism, role counts; artifact tests (skip if not retained): the real findings file
parses READY with the four named controls and uia labels on every node. Run:
`python -B -m unittest tests.test_av_uia_tree -v` → 11 OK.

## Limitations / notes
* Managed .NET Framework UIA only, via Windows PowerShell 5.1 (GAC UIAutomationClient/UIAutomationTypes);
  a classic COM CUIAutomation registration is still absent on this host, which is why this route is used.
* Tk windows are NOT covered: T-601 showed Tk exposes only an unnamed Pane root + unnamed Pane children
  in Raw/Control/Content views; Tk widget text route is OCR (T-596/T-599) or the app's own Tcl state.
* In this probe the WinForms children surface as `Pane` with names; pattern objects (Invoke/Value) were
  not exposed on this host, so no action automation — read-only evidence only.
* A first attempt calling ControlViewWalker from the PARENT process on the child window hung on this
  host (cross-process walker); the final probe reads in-process in the child. Method note: the script
  itself uses Add-Type -AssemblyName UIAutomationClient/UIAutomationTypes + System.Windows.Forms.
* No clicks, input, SendMessage/PostMessage, file writes outside -OutDir, network or runtime wiring.
