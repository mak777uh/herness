# T-597 AV-UI-FALLBACK-FIX — why Tk 8.6 children have empty Win32 text (PASS, investigation + tests)

**Verdict: PASS (investigation concluded; Win32 fallback cannot read Tk widget labels).**
Reproduced on this host's Tk 8.6.15: temp Tk window with `Button("Save")`, `Entry("typed-value")`,
`Label("Status label")` — Tk state holds the texts; Win32 sees toplevel class `TkTopLevel` with
caption "av-tk-probe" (GetWindowTextW and bounded WM_GETTEXT 11 chars) and children `TkChild`,
`TkChild`, `Static`, `Button` whose `GetWindowTextW`, `WM_GETTEXT` (SendMessageTimeoutW ok, 0 chars)
and `WM_GETTEXTLENGTH` are all 0; `GetDlgCtrlID` 0; the child with class `Static` is a Tk-managed
HWND without Win32 window text. Cross-process probe confirms the same for a separate Tk process
(only toplevel caption readable, clipboard not populated by Tk). Tk labels are Tcl objects painted
inside Tk's child HWNDs; no UIA-less Win32 message exposes them; in-process `cget("text")` is not an
external fallback; the Tk clipboard only has content if the app copies it (own-probe clipboard_append
appeared only for in-process Tk; external CF_UNICODETEXT read was empty). For an external reader:
degraded structure/rects only; widget text needs rendering + OCR (PrintWindow → T-596) or app cooperation.

Tests added: `tests/test_agent_view_win_fallback_tk.py` 2 methods (Tk captions/texts as measured,
native Win32 `STATIC` "Alpha" still read while empty child stays empty); `tests/test_agent_view_win_fallback.py`
9 methods still OK. Logs: lab/tasks/T-597-evidence/ (tk_probe.json, tk_probe.py, xproc_probe.log,
unittest-tk.log/run2, unittest-prev.log). Doc updated: docs/nexus/AV-WIN-FALLBACK-R0.md (§ T-597).

Limitations: no code change to core/agent_view_win_fallback.py was needed (the reader is correct);
only this Tk build/platform measured; OCR path itself is T-596 research (not run here).