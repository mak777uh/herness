# T-604 AV-UIA-WIN32 — managed .NET UIA probe of own WinForms window (PASS)

**Verdict: PASS (live READY with named controls; pure parser + tests offline).**
`tools/av_uia_native_probe.ps1`: child Windows PowerShell -STA WinForms Form ("AV UIA native probe") with
Label "Export saved. Invoice 2026.", Button "Save", TextBox "typed-value"; in-process
`AutomationElement.FromHandle(hwnd)` + ControlViewWalker read (read-only, no actions invoked), JSON
printed and saved. Measured: ok=true state=READY, 4 nodes (1 Window "AV UIA native probe" + 3 Pane:
"Export saved. Invoice 2026." / "Save" / "typed-value"), numeric AutomationIds 542379366 / 413139116 /
72362858, WinForms10 STATIC/BUTTON/EDIT class names, physical-px bounds, enabled True, offscreen False,
read_ms ~200. Note: children are exposed as Pane (no Invoke/Value patterns on this host's .NET UIA);
names/ids/rects are real UIA evidence (parser marks degraded:false). A parent-process walker attempt hung
(cross-process walker) — final design reads in-process in the child; no external window touched.

`tools/av_uia_tree.py` (pure stdlib): parse_findings/load → agentview.uia-tree.v1 nodes {id, role (agent
style), role_raw, control_type, name, automation_id, bounds, enabled, patterns, pattern_kinds,
source_layer:"uia", parent_id, …}, named_nodes, counts, warnings, ok/state; helpers find_named/has_named/
control_has_pattern/summary. Malformed nodes → warnings; unavailable document preserved; foreign schema
ValueError. Tests: tests/test_av_uia_tree.py 11 methods OK x2 (synthetic + retained artifact tests).
Docs: docs/nexus/AV-UIA-NATIVE-R0.md. Evidence: lab/tasks/T-604-evidence/ (uia-native-findings.json,
uia-native.stdout.err, unittest.log/run2). Limitations: Tk is Pane-only unnamed via UIA (T-601) → OCR
only (T-596/T-599); no pattern actions exposed here; managed .NET, Windows PowerShell 5.1; no runtime wiring.