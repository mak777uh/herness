# AV-GLYPH-ATLAS-R0 — glyph atlas + render-and-verify for 10pt UI text (T-618 EXP-GLYPH)

**Status: P0 experiment, honest POSITIVE result on our own rendered control lines; NOT a screen-OCR proof.**
Question (audit): at 10 pt a full OCR engine is fragile — does a prebuilt glyph atlas with exact/near
bitmap matching + render-and-verify give a high hit rate?  `tools/av_glyph_atlas.py`: pure-stdlib core
(atlas build, projection segmentation, hash/near lookup, CER/accuracy) + Pillow rendering
(`ImageDraw.text`, Segoe UI, 10 pt → 13 px at 96 dpi, solid white background, black ink).  No real
screen capture, no Tk input, no network.

## Method
* Atlas: 149 characters (ASCII letters/digits/punctuation + Cyrillic А..я incl. Ё/ё) each rendered
  separately with the same font/size, normalised (trim empty rows/columns) and stored in `Atlas`
  with an exact bitmap hash (`glyph_hash`: shape-prefixed sha1) and a near lookup by Hamming distance
  over normalised bitmaps (shape mismatch → no match).
* Lines: control strings rendered with the same font/size on a solid background; glyphs segmented by
  column projections (runs of inked columns); spaces inferred from gaps ≥ 4 px (Segoe UI 13 px space
  advance; measured letter gaps 1–2 px, word gaps 5–6 px); each segment looked up exact-first, then
  near if Hamming ≤ max_distance (0 in the reported run → all exact).
* Metrics: hit-rate = decoded non-space glyphs / expected non-space glyphs; CER = Levenshtein
  (reference, decoded) / len(reference); char accuracy = 1 − that; ns per line measured around
  `decode_line` (segmentation + lookup).  Render-and-verify: re-render the decoded hypothesis with the
  same font/size and compare the normalised (bounding-box-cropped) pixel bitmaps of source and
  hypothesis (exact equality + bit accuracy).

## Real results (this host, Segoe UI Regular, 10 pt = 13 px, atlas 149 glyphs, build ~0.0 ms)
| control line | decoded | hit-rate | CER | char acc | ns/line | render&verify |
| --- | --- | --- | --- | --- | --- | --- |
| Export saved. Invoice 2026. | Export saved. Invoice 2026. | 1.0 | 0.0 | 1.0 | 2916200 | exact=True bit_acc=1.0 |
| Save | Save | 1.0 | 0.0 | 1.0 | 705500 | exact=True bit_acc=1.0 |
| Status: OK (100%) | Status: OK (100%) | 1.0 | 0.0 | 1.0 | 2007500 | exact=True bit_acc=1.0 |
| Invoice 2026 | Invoice 2026 | 1.0 | 0.0 | 1.0 | 1954700 | exact=True bit_acc=1.0 |

Totals: lines 4, expected glyphs 54, hits 54 (hit-rate 1.0),
exact 54, near 0, misses 0, mean CER 0.0, ns/line mean
1895975 (1895.97 µs).  Hypothesis (hit-rate ≥ 85 %) is **supported on
identical-rendering control lines** (100 %), and every decoded line re-renders pixel-identical.

## Verdict (honest)
* POSITIVE for the narrow claim: when text is rendered with the very same font, size and rasteriser
  as the atlas, exact bitmap lookup + projection segmentation is perfect and cheap (≈1.7 ms/line).
* NOT yet proven for real screens: any difference in anti-aliasing (ClearType subpixel, gamma, DPI
  scaling, hinting, background not solid white, bold/other fonts) will break exact hashes and most
  likely drop the hit-rate; the near match (Hamming) is present but untested against real captures.
  OCR baseline T-600 at 10 pt was fragile — atlas is a promising deterministic alternative when the
  shell controls its renderer (Tk Canvas/PIL), not a general screen reader.
* Tk vs PIL: not directly compared here (no Tk rasterisation was taken); Tk `-size 10` maps to 13 px
  like PIL `pt_to_px(10)` = 13, but glyph bitmaps differ from PIL FreeType rendering by anti-aliasing.

## Tests (`tests/test_av_glyph_atlas.py`, 15 methods OK twice)
Pure stdlib on tiny synthetic bitmaps: normalisation, glyph hash stability/shape-sensitivity, atlas
exact/near/miss lookup + tie-breaks, Hamming/distance penalties, projection segmentation, word split,
reconstruct hit/miss accounting, Levenshtein/CER/accuracy, pt_to_px, normalized_pixels, empty bitmap
rejection; optional Pillow live tests: experiment on control lines (decode exact, CER 0, render&verify
exact), render-and-verify detects a wrong hypothesis, Cyrillic atlas built and decoded with hit-rate
> 0.8, CLI writes the JSON report.

## Repro
```
python -B -X utf8 tools/av_glyph_atlas.py --out lab/tasks/T-618-evidence/glyph-report.json
python -B -m unittest tests.test_av_glyph_atlas -v
```
