# AV-SHELL-CLICKTEXT-R0 — CLICK-BY-OCR-TEXT: clicking the button the agent READS (T-654)

**Status: P1 pilot, CONFIRMED: the click target is chosen from OCR of the own window's button row, not
from pre-known widget geometry.** `tools/av_click_text.py` (run with the T-624 dxcam venv python).

## Own window (as av_shell_v1)
Tk Toplevel "AV shell task" 560x220 at (80,80): Label `Invoice export` (20,20); real tk.Button
`Save` (20,56,64x30) whose command sets Label → `Export saved. Invoice 2026.` (first use; later `...2027.`)
and status `Saved`; real tk.Button `Clear` (100,56,64x30) → Label `Invoice export`, status empty;
Checkbutton `Auto-export` (20,100). Own hwnd/pid only.

## How the target is chosen by READ text
1. DXGI dxcam capture of the own window rect (memory only) → initial OCR: title band [0,0,560,55] text +
   **buttons band crop [0,46,560,44]** → Tesseract v5.4.0 `-l eng --oem 3 --psm 6` with TSV word boxes
   (`-c tessedit_create_tsv=1`; T-652 showed baseline psm6 reads "Save"/"Clear" exactly on these crops).
2. `parse_tsv_words` → words with pixel boxes; `find_token(words, "Save")` = case-insensitive word match
   (multi-word runs supported); `map_bbox(box, origin=(0,46))` → window coords; anchor = bbox centre.
   Live run: "Save" word box [34,66,36,13] → anchor [52,72]; "Clear" [112,65,39,14] → anchor [131,72].
   (These are OCR boxes, not the widget rectangles (20,56,64,30)/(100,56,64,30) — the OCR centroid sits
   inside the button and lands on it.)
3. Refusal: `refuse_reason(text, found, within_window, guard_ok)` — the window guard (alive, visible, own
   pid/hwnd/rect/title, fresh) must pass AND the requested text must have been read inside the window;
   otherwise NO click is dispatched and the verdict is UNKNOWN ("refused: text 'Delete' not found by OCR").
4. Guarded real click: activation click on own title text (not a button) + SendInput at the OCR anchor
   (SM_SWAPBUTTON=1 → RIGHTDOWN/RIGHTUP; activation click first because the window is in background).
5. Fresh DXGI frames → tile diff → changed-ROI OCR → verdict `verdict_after(before, after, expected,
   click_sent, unchanged)`: CONFIRMED only when the after OCR contains the expected new text and a click
   was sent; UNKNOWN/refuted if unchanged; MISMATCH otherwise.

## Live results (lab/tasks/T-654-evidence/run_*/report.json, run_*.log; rc0 each)
| run | request | OCR bbox (window px) | anchor (window px) | dispatch ms | action→first changed ms | verdict | tk state | initial scan ms / after ROI OCR ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| run_save | `Save` | [34, 66, 36, 13] | [52, 72] | 36.529 | 195.78 | CONFIRMED | {'save': 1, 'clear': 0, 'hits': 1} | 338.07 / [191.29] |
| run_save2 | `Save` | [34, 66, 36, 13] | [52, 72] | 47.337 | 206.68 | CONFIRMED | {'save': 1, 'clear': 0, 'hits': 1} | 300.93 / [193.98] |
| run_save3 | `Save` | [34, 66, 36, 13] | [52, 72] | 38.857 | 203.7 | CONFIRMED | {'save': 1, 'clear': 0, 'hits': 1} | 363.65 / [192.45, 214.69, 243.15, 264.23] |
| run_clear | `Clear` | [112, 65, 39, 14] | [131, 72] | 35.161 | 194.32 | CONFIRMED | {'save': 0, 'clear': 1, 'hits': 1} | 325.35 / [225.41] |
| run_delete | `Delete` | None | None | None | None | UNKNOWN | None | 313.88 / None |

- **3/3 Save runs CONFIRMED** (OCR anchor [52,72] every time, tk Save=1, Clear=0, after OCR of the changed
  title band `Export saved. Invoice 2026.`, status `Saved` in Tk state).  action→first changed frame
  195.8 / 206.7 / 203.7 ms; dispatch 36.5 / 47.3 / 38.9 ms; changed-ROI OCR 192–243 ms (fresh process per call).
- **Clear run CONFIRMED**: OCR anchor [131,72] (from the word "Clear" in the buttons band), tk Clear=1,
  Save=0, after OCR `Invoice export` (the reset title), status empty.
- **Negative `Delete`**: OCR read the band words ["Save","Clear"], no "Delete" → refused, no click
  object in the report, no action dispatched, verdict UNKNOWN ("refused: text 'Delete' not found by OCR").
- **Accuracy**: 4/4 addressed clicks reached the button whose OCR'd text was requested (Save ×3, Clear ×1);
  1/1 absent-text request refused with zero clicks.
- Honest observation: in run_save3 the window was partially covered by another desktop window during
  later frames (frames 3-4 showed changed tiles from the overlapping region and OCR of that band returned
  unrelated desktop text).  The verdict remained CONFIRMED because the first post-click changed frame
  (frame 1) OCR'd `Export saved. Invoice 2026.`; the changed-ROI OCR is a whole-line band diff and can see
  other windows if our window is occluded.  The tool keeps all frames in memory (no full frame saved) and
  only writes tiny ROI PNGs.

## Tests (`tests/test_av_click_text.py`, 11 pure-stdlib methods OK twice)
find_token (exact, case-insensitive, partial "Sav" no match, absent "Delete"/"Sove", empty, multi-word
same-line run, cross-line not a run); map_bbox origin + anchor (Save [52,72], Clear [131,72]);
anchor_in_window bounds; pick_action found/case/absent; refuse_reason (ok/not found/outside/precondition);
parse_tsv_words (valid/garbage/empty); verdict_after (CONFIRMED requires expected + click sent; refused even
with click flag; UNKNOWN refuted unchanged; MISMATCH for 2027 vs expected 2026 or empty after);
retained live artifact shape (3 Save runs anchor [52,72] save=1, Clear anchor [131,72], Delete refused).
Run: `python -B -m unittest tests.test_av_click_text -v`.

## Honest limitations
* Own Tk 560x220 window only (Segoe UI 11, Windows Tk 8.6.15, Tesseract 5.4.0.20240606); canvas/other
  toolkits (GTK/Qt/WinForms) were NOT tested here — plain Tk text buttons only; the T-652 result shows
  Checkbutton captions are polluted by the indicator glyph, so only plain-text buttons ("Save", "Clear",
  title) are targeted by read text.
* OCR was run on the known buttons-band sub-region ([0,46,560,44]) / title band — i.e. the WHERE-to-look is
  still from the known layout; only the WHICH-button/click point comes from read text.  Arbitrary screen
  text search is not implemented in this pilot.
* Outside this controlled own-render setting (ClearType/other sizes/fonts/themes) small-text OCR is
  fragile (T-625/T-652); upscaling/threshold did not help (T-652).
* Changed-ROI OCR uses full-width line bands: if another window overlaps our window's band, its content can
  appear in the band OCR (observed in one later frame of run 3; the verdict came from the first changed
  frame).  Killing/avoiding occlusion is not enforced.
* DWM compositing needs a topmost toggle on our own window (T-627); mouse buttons swapped (SM_SWAPBUTTON)
  and a background window consumes the first click for activation (T-631); timings vary with Tesseract warm
  state; per-call process spawn for OCR; no runtime wiring.
