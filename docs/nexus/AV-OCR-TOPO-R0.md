# AV-OCR-TOPO-R0 — Tesseract config topologies on SMALL own Tk labels (T-652 POLISH-OCR-TOPO)

**Status: P2 experiment, honest PARTIAL.** Own 560x220 Tk window rendered as av_shell_v1 (Label `Invoice export`,
real tk.Button `Save` at (20,56,64x30), real tk.Button `Clear` at (100,56,64x30), Checkbutton `Auto-export` at
(20,100), Segoe UI 11, light theme), captured 5 frames via PrintWindow of our own hwnd only; the same crops
(known sub-regions: title [20,20,130,24], save [20,56,64,30], clear [100,56,64,30], check [20,100,130,24])
were fed to 17 Tesseract (`-l eng --oem 3`) configurations:
baseline rgb psm6/7/11, gray psm6/7/11, gray+threshold(128) psm6/7/11, up2x bicubic psm6/7/11, up3x bicubic
psm6/7/11, up2x rgb psm6/11 (PIL preprocessing).  Warm-up call before timing; metrics per config×region:
exact matches (normalised), CER (median), ms per call (median).  Timing here includes a fresh Tesseract
process per call (cold-ish process) → ~350–450 ms/call; numbers are relative.

## Results (lab/tasks/T-652-evidence/run/ocr-topo-report.json; table ocr-topo-table.md)
| config | title exact | save exact | clear exact | check exact | ALL exact | CER median | ms median |
| --- | --- | --- | --- | --- | --- | --- | --- |
| baseline_rgb_psm6 | 5/5 | 5/5 | 5/5 | 0/5 | 15/20 | 0.0 | 373.94 |
| sparse_rgb_psm11 | 5/5 | 5/5 | 5/5 | 0/5 | 15/20 | 0.0 | 399.01 |
| single_rgb_psm7 | 5/5 | 5/5 | 5/5 | 0/5 | 15/20 | 0.0 | 378.98 |
| gray_psm6 | 5/5 | 5/5 | 5/5 | 0/5 | 15/20 | 0.0 | 406.47 |
| gray_psm7 | 5/5 | 5/5 | 5/5 | 0/5 | 15/20 | 0.0 | 413.03 |
| gray_psm11 | 5/5 | 5/5 | 5/5 | 0/5 | 15/20 | 0.0 | 435.46 |
| thr_psm6 | 5/5 | 5/5 | 5/5 | 0/5 | 15/20 | 0.0 | 409.1 |
| thr_psm7 | 5/5 | 5/5 | 5/5 | 0/5 | 15/20 | 0.0 | 396.09 |
| thr_psm11 | 5/5 | 5/5 | 5/5 | 0/5 | 15/20 | 0.0 | 423.99 |
| up2_psm6 | 5/5 | 5/5 | 5/5 | 0/5 | 15/20 | 0.0 | 437.89 |
| up2_psm11 | 5/5 | 5/5 | 5/5 | 0/5 | 15/20 | 0.0 | 447.26 |
| up2_psm7 | 5/5 | 5/5 | 5/5 | 0/5 | 15/20 | 0.0 | 435.7 |
| up3_psm6 | 5/5 | 5/5 | 5/5 | 0/5 | 15/20 | 0.0 | 456.18 |
| up3_psm11 | 5/5 | 5/5 | 5/5 | 0/5 | 15/20 | 0.0 | 397.35 |
| up3_psm7 | 5/5 | 5/5 | 5/5 | 0/5 | 15/20 | 0.0 | 398.13 |
| up2_rgb_psm6 | 5/5 | 5/5 | 5/5 | 0/5 | 15/20 | 0.0 | 367.91 |
| up2_rgb_psm11 | 5/5 | 5/5 | 5/5 | 0/5 | 15/20 | 0.0 | 374.93 |

## What is read (5 frames each, own render, PrintWindow crops)
| region | expected | baseline rgb psm6 (5 frames) | notes |
| --- | --- | --- | --- |
| title | Invoice export | 5/5 exact | all 17 configs exact |
| Save | Save | 5/5 exact | all 17 configs exact |
| Clear | Clear | 5/5 exact | all 17 configs exact |
| Auto-export (checkbutton) | Auto-export | **0/5** — OCR "T Auto-export" | the checkbutton's indicator glyph is read as a leading "T" (or "F", "IT", "1") by every config; threshold gives "F Auto-export" at psm6; up3 psm7 "IT Auto-export" |

- **Small buttons ARE readable by OCR when cropped to their known sub-region**: "Save" and "Clear" are
  exact in 5/5 frames with baseline `eng psm6` (and every other config tried).  The title "Invoice export"
  is exact 5/5 everywhere.
- **The Checkbutton caption is not exactly readable** through these crops: the indicator box + caption
  region yields "T Auto-export"/"F Auto-export"/"IT Auto-export" → the caption suffix "Auto-export" is
  read correctly but the leading indicator glyph poisons exact match.  All 17 configs score 0/5 on check;
  aggregate best = 15/20 exact (title+save+clear), CER median 0.0 because wrong check texts are close.
- Best by exact-rate then CER then ms: up2_rgb_psm6, baseline_rgb_psm6, up2_rgb_psm11, single_rgb_psm7, thr_psm7, up3_psm11 (differences are small; upscaling/gray/threshold
  do NOT improve the exactness here and cost ~same time; baseline is already in the top group by ms).
- **Voting / heuristic**: majority vote over all 17 config outputs per region×frame: title 5/5, save 5/5,
  clear 5/5, check 0/5 (winner 'T Auto-export' 11/17 votes); first-exact-ranked picker: same (check 0/5).
  No heuristic recovers "Auto-export" exactly because no config produced it.
- Practical answer for the agent's ability to click by READ text rather than geometry: for our own
  rendered Tk buttons with known sub-region crops — **yes to read "Save"/"Clear"** (5/5 exact baseline),
  but the click target still comes from known geometry in the pilot; for the checkbutton caption the
  indicator glyph contaminates OCR (use a crop excluding the indicator, or text-similarity matching, or
  keep geometry).  Outside this controlled own-render setting the earlier small-text fragility stands.

## Heuristic (simple)
`first_exact(reference, ranked)` picks the first config whose normalised text equals the reference, else
the highest-ranked non-empty text; `vote(texts)` returns the mode (tie → longer, then first).  Both pure
stdlib, tested.  For Auto-export both fail exactly (no source text equals it) — kept as honest negative.

## Tests (`tests/test_av_ocr_topo.py`, 11 methods OK twice)
norm/levenshtein/cer/exact; vote majority/tie/empty; first_exact; parse_tsv (valid, empty, garbled);
summarize_config per-region filtering; configs list (17 names, no duplicates); regions/expected.
Run: `python -B -m unittest tests.test_av_ocr_topo -v`.

## Repro
```
python -B tools/av_ocr_topo.py --out lab/tasks/T-652-evidence/run --frames 5 --capture printwindow
```
Limitations: own Tk window only (PrintWindow of own hwnd; no other window/screen); Segoe UI 11 at 560x220;
Windows Tk 8.6.15; portable Tesseract 5.4.0.20240606; timing is per-call process spawn (not a persistent
API); sub-region crops use the known geometry of av_shell_task; the checkbutton crop includes the indicator
glyph (a crop starting after the indicator might read the caption exactly — not tested here); no runtime wiring.

## T-655/T-658 CHECKBOX-LABEL — follow-up: can OCR read the Checkbutton caption? (PASS)

Continues T-652's open question (checkbutton caption 0/5 exact — indicator glyph `T`/`F`/`IT` contaminates
OCR).  executor-research collected the full measurement grid then the session died mid-calibration;
T-658 (devin) finished the policy + tests + this section on the same evidence
(`lab/tasks/T-655-evidence/`).

### Caption crop grid (own 560x220 Tk fixture, PrintWindow; 5 frames × offsets 0/16/18/20/22/24px ×
rgb/gray/up2x × psm 6/7/11 = 225 modified + 5 baseline samples; `measured-checkbox.json` caption_table)

- **offset 0 (indicator included)**: raw OCR `T Auto-export` all 5 frames — literal exact 0/5;
  suffix `Auto-export` readable after stripping the leading glyph token.
- **offsets 16/18/20**: rgb/gray still read `‘Auto-export` (leading quote, indicator edge bleeds) —
  literal 0/15; **up2x upscale reads `Auto-export` exact 15/15** at every offset.
- **offsets 22/24**: all three preprocessings (rgb/gray/up2x) read `Auto-export` exact 15/15 —
  the indicator is fully excluded by then.
- **Answer**: yes — caption IS OCR-readable when the crop starts ≥22px after check_x (any preprocessing)
  or ≥16px with 2x upscale; psm 6/7/11 all work on these crops.  Exactness is crop-geometry-bound, not
  config-bound: no Tesseract config fixes the indicator-inclusive crop (T-652's 17-config sweep).

### Normalization rules (`tools/av_checkbox_policy.py`, pure stdlib)

- `literal_match` — exact caption only; `‘Auto-export`, `T Auto-export` rejected.
- `strip_leading_glyph`/`suffix_match` — strips ONE leading token in {t,f,it,true,false}
  (case/whitespace-insensitive) then compares; `True`/`False`/`IT` English-word ambiguity is a known
  false-match surface → callers matching untrusted text must whitelist expected labels.
- `state_tokens` — advisory only: leading `t|f|it` → OFF token else UNKNOWN; never safety authority.

### Indicator state ON/OFF (own toggled frames, `state_frames` 10 = 5 ON + 5 OFF)

- **Ink-count rule** (`state_from_ink_count`, calibrated on this fixture only): pixels <128 in the
  known indicator box; 0 dark → OFF, ≥8 → ON, 1–7 → ON only with the measured anti-aliased signature
  (varied tones incl. mid values), else UNKNOWN — a uniform pure-black partial may be artifact/occlusion.
- Measured: ON frames dark_pixel_count = 15 (range [15,15]), mean luma 151.3; OFF = 0, luma 253.7.
  **mean-luma threshold misclassifies ON as OFF** (151 < typical OFF threshold) — rejected, kept as
  documented negative; ink-count classifier 10/10 correct on the fixture.
- Prefix-region OCR corroborates: ON frames read `Auto-export` (no leading glyph) 15/15;
  OFF frames read `T Auto-export` 15/15 — OCR token and ink state agree on this fixture.

### Tests (`tests/test_av_checkbox_r0.py`, 10 methods OK twice)

literal/suffix/glyph rules incl. True/False ambiguity + whitelist caveat; token advisory;
invalid/empty pixel rejection; actual measured caption grid replayed from evidence JSON
(225 modified + 5 baseline samples verified, not re-claimed); actual ON/OFF state frames replayed.
Run: `python -B -m unittest tests.test_av_checkbox_r0 -v`.

### Limits

Own Tk fixture + own PrintWindow captures only; threshold 128/counts calibrated on THIS
rendered checkbox (Segoe UI 11, light theme) — other themes/toolkits need recalibration;
`state_from_indicator_image` raises on unexpected region shape rather than guessing;
no general "checkbox detector" claim; no runtime wiring into av_shell_v1 yet.
