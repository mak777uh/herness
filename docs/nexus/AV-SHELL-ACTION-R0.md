# AV-SHELL-ACTION-R0 — closed-loop action pilot on OUR OWN Tk window (T-631 PILOT-ACTION)

**Status: P0 pilot, end-to-end CONFIRMED on our own 520x160 Tk window: precondition guard → real system
click (SendInput) on the button → programmatic window change → fresh DXGI capture → tile diff → changed-ROI
OCR → JSONL event + terminal render.** `tools/av_shell_action.py`:

1. **Own window only** (allowlist): Tk Toplevel "AV shell action", client 520x160, screen origin from
   `winfo_rootx/y`, light theme; Label `Export saved. Invoice 2026.` at (20,20); a real `tk.Button`
   "Save" at (20,56,64x30) whose command sets Label to "Export saved. Invoice 2027." and a status Label
   "Saved"; status label empty initially.  Top-level hwnd/pid: 209398874 / 30788
   (child hwnd 133115472); window rect observed by GetWindowRect: x=100,
   y=100, w=538, h=207.
2. **Precondition guard** (`check_preconditions`, pure): alive, visible, hwnd non-zero, same pid/hwnd/
   title, same x/y/w/h, observation fresh (max_age_ms).  Checked at start and immediately before the click
   — both ok=True (`reasons: []`).  If any check fails the tool refuses: verdict UNKNOWN, no click.
3. **Real system click**: the click target comes from the KNOWN geometry of our own window
   (`button_screen_center` = [161, 209] = button
   bbox centre), NOT from OCR (small-button OCR is fragile, see T-625).  `dispatch_click` = ctypes
   `SetCursorPos` + `SendInput` primary-button down/up.  Host detail: Windows reports mouse buttons swapped
   (`SM_SWAPBUTTON` = 1), so with plain LEFTDOWN/UP Tk saw button num 3 (right) and the `tk.Button` did not
   fire; the tool reads `GetSystemMetrics(23)` and sends RIGHTDOWN/RIGHTUP when swapped (flags
   {down: 8, up: 16}), which Tk sees as the logical left button (num 1) and the button fires.  The first
   click into a background window acts as activation; the guarded action is a second click at the same
   coordinates after the window is foreground/topmost.  `activation_click` ms 38.859;
   **action dispatch ms 37.157** (cursor [161, 209],
   sent_down 1, sent_up 1).
4. **Window reacts programmatically**: tk button command ran 2 time(s);
   Label after = `Export saved. Invoice 2027.`, status after = `Saved`.
5. **Observe**: DXGI dxcam capture of the window region (T-624 temp venv, numpy backend; full frames in
   memory only, never saved — `full_frames_saved: false`), warm OCR of the changed ROI:
   initial OCR `Export saved. Invoice 2026.` (168.02 ms); after click changed tiles
   [{'x': 0, 'y': 1, 'w': 64, 'h': 40}] → ROI [0, 0, 520, 51] → OCR
   `Export saved. Invoice 2027.` (180.52 ms).  **time to first changed frame
   377.37 ms** after dispatch.  Later frames: no change.
6. **Verdict (TaskContract style)**: before `Export saved. Invoice 2026.` vs after `Export saved. Invoice 2027.`
   contains the expected new text → **CONFIRMED** (`confirmed: true`); `new_label_seen`
   True; `status_seen` True — note OCR was taken on the label line band
   (y 0..51) which does NOT contain the status label at y≈96, so the status "Saved" was verified in the Tk
   widget state (`status_text_after`), not by OCR.  If after == before → UNKNOWN/refuted; OCR mismatch →
   MISMATCH (never confirmed).
7. **Events JSONL + terminal view**: `events.jsonl` per frame {ts, frame, changed_tiles, rois[{rect,
   ocr_text, ms}], phase, action}; state rendered via `tools.av_screen_terminal.render_screen/render_delta`:
   `screen rev=2 cursor=- focus=- opaque=0 simulated=1
[roi-0] @(0,0) text enabled — Export saved. Invoice 2027. | 520x51 ocr_simulated c=1.000`.

## Honest limitations / findings
* The coordinates of the click come from our own geometry (button bbox centre) — not from OCR.
* Environment quirk 1 (T-627): Desktop Duplication needed the window to be composited/presented (topmost
  toggle on our own window) before captures showed the real content.
* Environment quirk 2 (this task): the desktop has SM_SWAPBUTTON=1 (buttons swapped); SendInput must use
  the physical primary button flags (RIGHTDOWN/RIGHTUP) for Tk to see logical button 1.  A background
  window also consumes the first click for activation, so the pilot does an activation click then the
  action click — both guarded.
* Only our own window is clicked (allowlist hwnd/pid/rect/title checked); no other window is touched or read.
* status "Saved" is observed in Tk state only (not in OCR band); the OCR text is the new label.
* Cold/warm OCR: this run's OCR took 168.02 ms (initial) and 180.52 ms (after click).
* No runtime wiring; temp dxcam venv is a T-624 artifact.

## Tests (`tests/test_av_shell_action.py`, 16 methods OK twice)
Pure stdlib synthetic traces: precondition ok; refused when not alive / not visible; refused when moved,
pid changed, hwnd 0; refused on missing / stale observation; refused on title change; verdict CONFIRMED;
UNKNOWN/refuted when unchanged; MISMATCH when changed but not expected; refused → UNKNOWN; ocr_matches
whitespace/case; time_to_first_change; event_line shape; merge_state id kept + sanitised + empty OCR "?";
render_state/render_delta via terminal projector; diff_frames; retained live-run artifact shape (skipped
if absent).  Run: `python -B -m unittest tests.test_av_shell_action -v`.

## Repro
```
%TEMP%\av-dxcam-t624\venv\Scripts\python.exe -B tools/av_shell_action.py --out <dir> --frames 6 --interval 0.15
```
