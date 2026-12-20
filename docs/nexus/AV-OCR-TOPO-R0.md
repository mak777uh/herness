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
