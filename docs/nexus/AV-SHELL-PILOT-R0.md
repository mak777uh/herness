# AV-SHELL-PILOT-R0 — first end-to-end sensor pilot on an OWN temp Tk window (T-627 PILOT-SENSOR)

**Status: P0 pilot, works end-to-end on our own 520x160 Tk window with DXGI (dxcam) capture; honest
fallback and caveats below.** `tools/av_shell_pilot.py` (stdlib core + optional numpy/PIL/dxcam/Tesseract):

1. **Own window:** Tk Toplevel "AV shell pilot" 520x160 at screen position (100,100) (client rect reported
   by winfo_rootx/y: e.g. 108,131 on this host), light theme `#f4f4f4`/`#101010`, Label
   "Export saved. Invoice 2026." at (20,20) and flat label-button "Save" at (20,70), Segoe UI 11. No other
   window is touched; no input events are sent.
2. **Capture:** DXGI Desktop Duplication via dxcam (temp venv of T-624: %TEMP%\av-dxcam-t624\venv\Scripts\python.exe,
   `dxcam.create(output_idx=0, processor_backend="numpy")`, `grab(region=window rect)`). The full screen
   region around our window is produced in memory and **never written to disk** (full frames are never
   saved; only tiny ROI crops go to OCR temp PNGs). If dxcam is not importable the same tool falls back to
   PrintWindow(PW_RENDERFULLCONTENT) of our own hwnd, flagged `printwindow-fallback` in the report.
3. **Tile diff:** `tools.av_shell_capture.tile_diff` on packed RGB24 bytes (tile 16 px) + `coalesce_tiles`
   (gap 1), changed tiles → ROIs (tile rect ± margin; for a thin text-line tile the ROI is the full-width
   text band so Tesseract sees the whole line) → changed ROI + margin.
4. **OCR only changed ROIs:** portable Tesseract v5.4.0.20240606 (`%TEMP%\dsh-t592-ocr\portable\tesseract.exe`,
   or `--tesseract` / `AV_PILOT_TESSERACT`), `-l eng --oem 3 --psm 6`; image passed as a temp PNG of the ROI
   only.
5. **Incremental events JSONL** per frame: `{ts, frame, changed_tiles, rois:[{rect, ocr_text, ms}],
   capture_ms, event_ms}` in `events.jsonl` (plus a report JSON).
6. **Terminal visualisation** through `tools.av_screen_terminal.render_screen` / `render_delta` on a tiny
   state model (each ROI = element with id, rect, text, source "ocr_simulated", conf).
7. **Mutation at frame N:** the label text is changed programmatically to "Export saved. Invoice 2027."
   (default at frame ~N/2+1).

## Real numbers (this host, lab/tasks/T-627-evidence/run3/)
- backend `dxgi-dxcam`; frames 14; changed frames [9]; ROI
  observations 1; OCR texts ['Export saved. Invoice 2027.'].
- **new text seen in changed ROI: True** (new_text_roi_hits 1, old
  text hits before mutation 0 because the first frames have no change → no OCR).
- ROI: `{'rect': [0, 0, 520, 54], 'ocr_text': 'Export saved. Invoice 2027.', 'ms': 1719.19}` (full-width line band y≈0..54).
- timing: capture mean 9.86 ms, diff mean 8.85 ms, Tesseract OCR mean
  1719.19 ms (cold-start first call on this code page was ~0.8–1.7 s; warm
  runs earlier were 0.25–0.5 s), total per-frame processing mean 143.69 ms; `event_ms`
  (ts of the changed frame minus mutation timestamp) max 2778.84 ms. Tesseract cold-start
  dominates the latency; the capture+diff path is ≈10–20 ms per frame.
- terminal state: `screen rev=10 cursor=- focus=- opaque=0 simulated=1
[roi-0] @(0,0) text enabled — Export saved. Invoice 2027. | 520x54 ocr_simulated c=1.000`.

## Honest limitations / findings
* **DWM/Desktop-Duplication quirk on this hybrid-GPU host:** the very first DXGI frames showed the plain Tk
  window uncomposited (darker edges, mean ≈246 vs 242); `new_frame_only=True` grabs stayed on that cached
  frame, and an idle Tk label change was not visible.  A topmost-flag toggle on our own window makes DWM
  present the composited picture; the pilot captures the composited OLD-text window as baseline, then
  mutates, and the next frame shows the change.  This is a workaround, not a general capture guarantee.
* DXGI captures the composited desktop region (may include whatever overlaps the window): it is kept in
  memory only; no full frame is persisted.  The pilot uses our own window at a known position.
* OCR is only run on changed ROIs: the first frames (no change) produce no OCR; the tiny "Save" button was
  not in the changed ROI and was never OCR-ed in this run.
* The text change (last digit) is tiny at 11 pt; Tesseract sees the full label band in the ROI and returns
  the new sentence, but small/partial ROIs failed earlier (e.g. "Expt"/"Export" when the ROI cut the
  word) — the full-width band ROI is a deliberate trade-off (more OCR over blank area).
* Per-frame latency here excludes Tesseract cold start in warm runs; the first OCR call in a run can take
  ~1–2 s.
* No runtime wiring; own window only; the dxcam venv is a temp artifact of T-624.

## Pure helpers / tests (`tests/test_av_shell_pilot.py`, 13 tests OK x2)
pack_rgb24, tile_rects, expand_rect, rois_from_tiles, merge_neighbor_rois, text_line_roi, crop_rgb24,
rgb24_to_rows, measure_text/ocr_matches_expected, event_line, merge_observation_state (id kept on overlap,
control chars sanitised, empty OCR → "?" conf 0), render_state/render_state_delta via
av_screen_terminal, summary_metrics, plus a shape test on the retained run3 artifacts (skipped if absent).

## Repro
```
%TEMP%\av-dxcam-t624\venv\Scripts\python.exe -B tools/av_shell_pilot.py --out <dir> --frames 14 --capture auto --interval 0.15 --margin 10 --ocr-psm 6
python -B -m unittest tests.test_av_shell_pilot -v
```


## T-643 fix (2026-12-20) — target_score normalization

`target_score` now normalizes **both sides**: `_vocab_key()` = whitespace-collapse + casefold + strip trailing punctuation `.,:;!?|`, applied to the recognized text and to every entry of `own_allowed_vocab`. Previously only the input was stripped, so dictionary entries with trailing punctuation (`Export saved.`, `Waiting for export...`) never matched. `raw` still returns the whitespace-normalized original recognition (not lowercased). Regression tests: `tests/test_t636_attention_policy.py::test_target_score_regression_trailing_punctuation_vocab` + updated `test_target_score_and_normalize_text`. Pure helper only; no live capture.
