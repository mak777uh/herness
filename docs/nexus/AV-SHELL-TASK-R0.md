# AV-SHELL-TASK-R0 — multi-element closed-loop pilot on OUR OWN Tk window (T-635 PILOT-TASK)

**Status: P0 pilot, CONFIRMED end-to-end: own 560x220 Tk window with several elements → DXGI dxcam
capture (in memory only) → tile diff 16 px → coalesce ROI (full-width line bands) → Tesseract psm 6 on
changed ROIs → persistent element state with stable eids (IoU + text similarity) → events
appeared/changed/gone/moved with eid → terminal render/delta → guarded OS click on Save → OCR
verification → CONFIRMED.** `tools/av_shell_task.py` (run with the T-624 dxcam venv python).

## Own window
Toplevel "AV shell task", client 560x220 at screen (80,80): Label `Invoice export` (title, y=20), real
tk.Button `Save` (20,56,64x30; command: title → `Export saved. Invoice 2026.` on first use, `Export saved.
Invoice 2027.` on later uses, status Label `Saved`), second button `Clear` (100,56,64x30; resets title
to `Invoice export` and empties status), Checkbutton `Auto-export` (20,100).  Top hwnd/pid and
GetWindowRect are recorded; allowlist = own hwnd + pid.

## Pipeline and thresholds
1. DXGI via dxcam (temp venv `%TEMP%\av-dxcam-t624\venv`, numpy backend), region = own window rect,
   **full frames kept in memory only** (`full_frames_saved: false`).
2. Initial full scan = 3 line-band OCRs of the initial frame: title band [0,0,560,52], buttons band
   [0,52,560,48], checkbox band [0,100,560,44] (Tesseract `-l eng --oem 3 --psm 6`).  Result here:
   'Invoice export' (403.45 ms), 'Save Clear' (458.13 ms), 'T Auto-export'
   (398.25 ms) — OCR reads the button/checkbox row as text, the small glyphs are fragments
   ("Save Clear", "T Auto-export"), which is enough for identity tracking of the bands.
3. tile diff: `av_shell_capture.tile_diff` on packed RGB24 (tile 16 px) + `coalesce_tiles(gap=1)`;
   changed tiles → ROI + margin (`--margin 10`); thin text rows (h ≤ 48) become a FULL-WIDTH line band
   (rois_for_tiles); overlapping/near ROIs merged (`merge_neighbor_rois(gap=2)`).
4. OCR only changed ROI(s) (Tesseract v5.4.0.20240606, `--psm 6`), image = ROI PNG only.
5. **Persistent state / stable eids** (`update_state`): elements `{eid:"el-N", role:"text", rect_px, text,
   source:"ocr", conf}`; identity between old element and new observation (`same_element`):
   IoU(old.rect_px, new.rect_px) ≥ **0.30** AND |centre shift| ≤ **0.60 × max(old.h, new.h)** AND height
   ratio ≤ **1.5** AND ( text_similarity(old.text,new.text) ≥ **0.25** OR IoU ≥ **0.5** ).
   text_similarity = 1 − levenshtein(normalised a, b)/max(len).  Geometry is dominant: the same label
   whose text changes (2026→2027, or `Invoice export` → `Export saved. Invoice 2026.`) keeps the SAME eid
   as `changed` (not gone+new) when the band stayed in place (IoU ≥ 0.5); weak overlap ([0.30, 0.5)) needs
   text similarity; a label elsewhere gets a new eid (`appeared`); a `gone` is emitted only for an old
   element whose centre lies inside a re-read observed ROI and was not matched (elements outside the
   changed ROI were not observed and persist untouched).  Greedy best-score matching; ids never reused.
   Events: appeared/changed/gone/moved with eid (+ from/to/rect).
6. Terminal render/delta through `tools.av_screen_terminal.render_screen/render_delta` (state rev = seq,
   source `ocr_simulated`).
7. Guarded click: `check_preconditions` (alive, visible, hwnd, pid, hwnd, rect, title, freshness) checked
   before activation click and immediately before the action click.  Click coordinates come from the
   KNOWN button geometry (not OCR — small-button OCR is weak, T-625).  Host quirk handled: SM_SWAPBUTTON=1
   → SendInput RIGHTDOWN/RIGHTUP (logical left button for Tk); an activation click on the title text (our
   own label, not a button) brings the window to the foreground, then the action click lands on Save.
8. Verdict (`choose_verdict`): OCR of the after-frame contains `Export saved. Invoice 2026.` → CONFIRMED;
   unchanged → UNKNOWN/refuted; other change → MISMATCH (never confirmed); refused → UNKNOWN.

## Real numbers (lab/tasks/T-635-evidence/run/task-report.json, task-run.log; Tk 8.6.15, Python 3.13.15, dxcam venv)
- backend `dxgi-dxcam`; window top_hwnd 143857854, pid 24592, region [89, 118, 649, 338];
  precondition ok True (reasons []).
- **initial scan (3 band OCRs + capture) 1551.11 ms**; OCR ms initial
  [403.45, 458.13, 398.25]; changed-ROI OCR 506.67 ms (warm); per-changed-frame latency
  514.76 ms (frame 1: diff+OCR+state+delta); later frames no change
  ([2, 3, 4, 5]).
- activation click 39.621 ms; **action dispatch 48.276 ms**
  (cursor [141, 189], flags {down:right-flag}, swapped True);
  **time to first changed frame 216.63 ms**; total after action
  1420.02 ms.
- tk state: {'hits': 1, 'save': 1, 'clear': 0, 'check': 0}; widget after: label `Export saved. Invoice 2026.`, status `Saved`,
  check False.
- changed tiles [{'x': 0, 'y': 1, 'w': 66, 'h': 44}] → ROI [0, 0, 560, 55] → OCR `Export saved. Invoice 2026.`;
  events: {'appeared': 3, 'changed': 1, 'gone': 0, 'moved': 1} (initial 3 appeared: el-1 title band, el-2 buttons band, el-3 checkbox band);
  after frame 1: moved el-1 [0,0,560,52]→[0,0,560,55], **changed el-1 `Invoice export` → `Export saved. Invoice 2026.`**
  (same eid), el-2/el-3 persisted untouched (no gone).
- verdict **CONFIRMED** (after observation contains expected text); terminal screen:
  `screen rev=2 cursor=- focus=- opaque=0 simulated=1
[el-1] @(0,0) text — Export saved. Invoice 2026. | 560x55 ocr_simulated c=1.000
[el-2] @(0,52) text — Save Clear | 560x48 ocr_simulated c=1.000
[el-3] @(0,100) text — T Auto-export | 560x44 ocr_simulated c=1.000`; delta: `screen rev=2 cursor=- focus=- opaque=0 simulated=1
~set el-1 [el-1] @(0,0) text — Export saved. Invoice 2026. | 560x55 ocr_simulated c=1.000`.

## Honest limitations
* OCR reads the small buttons/checkbox row as fragments ("Save Clear", "T Auto-export"); click target
  comes from known geometry, not OCR.  The click on Save was the first use → title `Export saved.
  Invoice 2026.`; the 2027 transition is covered by unit tests / identity logic (not in this run because
  the activation click is on the title text, not the button).
* Elements are OCR line-band texts with one eid per band; individual buttons within a band are not
  separate elements in this pilot.
* DWM compositing quirk (T-627: topmost toggle to present the window); SM_SWAPBUTTON=1 quirk + activation
  click (T-631); only our own window clicked/observed; status "Saved" verified in Tk state (not in OCR band).
* Initial OCR numbers vary run to run with Tesseract cold/warm state (multiple runs: scan 0.8–2.1 s,
  warm OCR 0.18–0.54 s); JSON numbers are from the retained run.
* No runtime wiring.

## Tests (`tests/test_av_shell_task.py`, 17 methods OK twice)
Identity: text_similarity (case/whitespace, empty, 2026→2027 ≈0.85); iou/center; label text change keeps
identity; new label elsewhere/too far or height ratio → new; weak-overlap text similarity decides; shift
beyond 0.6h → different; initial appeared; text change keeps eid as changed (not gone/new) and untouched
elements persist; new text → new eid + gone old; moved; gone only inside observed ROI & persists outside;
empty OCR not an observation; terminal render/delta; ROI full-width band for thin tiles; merge neighbor
ROIs; precondition ok/refusals (not alive/visible, moved, pid, hwnd 0, stale); verdicts CONFIRMED /
UNKNOWN-refuted / MISMATCH / refused; time_to_first_change; ocr_matches; retained run artifact shape.
Run: `python -B -m unittest tests.test_av_shell_task -v`.

## Repro
```
%TEMP%\av-dxcam-t624\venv\Scripts\python.exe -B -X utf8 tools/av_shell_task.py --child --out <dir> --frames 5 --interval 0.15
```
