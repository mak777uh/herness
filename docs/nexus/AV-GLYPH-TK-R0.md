# AV-GLYPH-TK-R0 — glyph atlas on REAL Tk pixels (T-625 EXP-GLYPH-TK)

**Status: P1 experiment, NEGATIVE result for a fixed glyph atlas on Tk-rendered pixels (honest, measured).**
`tools/av_glyph_tk_probe.py` shows one own Tk Toplevel (light theme `#f4f4f4`/`#101010`, 640x150) with a
Label `Export saved. Invoice 2026.` and a flat tk.Label button `Save` (tk.Button on Windows ignores bg, so
the button is a flat tk.Label pair — pixel-equivalent, documented), captures its own client area with
PrintWindow(PW_RENDERFULLCONTENT) into a DIB -> PNG (no other window, no input), then:
1. decodes the widget crops with the T-618 PIL atlas (Segoe UI Regular 10 pt, 149 glyphs);
2. builds an atlas from TK's own rendering of the 83-char alphabet (same Tk font, one alpha window of
   single-character tk.Labels captured by PrintWindow, glyphs segmented by column projections, normalised);
3. decodes the Label and Button rows with that Tk atlas (exact bitmap hash, then near Hamming <= 8);
4. runs portable Tesseract v5.4.0.20240606 (temp T-592 env: %TEMP%\dsh-t592-ocr\portable\tesseract.exe,
   `--psm 6`) on the SAME PNG as the OCR baseline;
5. render-and-verify with Tk: re-render the decoded hypothesis in a new Tk window with the same font and
   compare the widget crops bit-by-bit with the original capture.

## Real numbers (this host, Windows 10.0.26100, Python 3.13.15, Tk 8.6.15; lab/tasks/T-625-evidence/run/)
| family | size (pt) | PIL atlas hit L / B | Tk atlas hit L / B | Tk atlas decoded L / B | Tesseract L / B hit | Tesseract text |
| --- | --- | --- | --- | --- | --- | --- |
| Segoe UI | 10 | 0.1667 / 0.0 | 0.2083 / 0.25 | `E?p?? s????? In????? ?????` / `S???` | True / True | 'Export saved. Invoice 2026.\r\nSave' |
| Segoe UI | 11 | 0.0 / 0.0 | 0.125 / 0.5 | `????? s????' In????? ????'` / `S??e` | True / True | 'Export saved. Invoice 2026.\r\nSave' |
| Segoe UI | 12 | 0.0 / 0.0 | 0.0417 / 0.5 | `F???? ?????' I???!?? ????'` / `S??e` | True / True | 'Export saved. Invoice 2026.\r\nSave' |

* **PIL atlas (T-618) on Tk pixels: 0–0.17 hit-rate** — the T-618 Segoe UI 10 pt atlas uses PIL
  FreeType (grayscale AA, 13 px), Tk uses Windows GDI ClearType (subpixel rendering, Tk size 10 = 13 px
  but different hinting/gamma).  Exact hashes miss nearly everything; near Hamming within 4 does not recover.
* **Tk atlas (same Tk font, rendered from Tk itself): best 0.5 on the tiny button "Save" at size 11/12,
  ≤0.25 on the label** — even with the same Tk engine, single-character glyphs rendered alone vs glyphs
  inside a full label differ by 1-2 AA rows/columns (edge hinting/kerning context), e.g. the label "E" is
  9 rows, the isolated atlas "E" is 10 rows (extra bottom AA row); the same glyph can be split or merged
  (the "."+space+"I" columns merge into one segment, "e"/"x" differ by 1-2 px of weight).  Matching then
  fails for exactly the glyphs that matter.
* **Tesseract on the same PNG: Label and Button both found (label_hit True, button_hit True) at all three
  sizes** (whole-window OCR `--psm 6`, text listed above) — i.e. on real Tk pixels OCR is the working
  route and the fixed atlas is not (consistent with T-600/T-608 fragility of 10 pt for atlas-like
  approaches, and with T-599 OCR E2E).
* **Render-and-verify (Tk re-render of decoded hypothesis)**: exact=False for every combo — the decoded
  hypothesis is wrong, so re-rendered pixels differ; R&V correctly rejects it (useful negative control).

## Parser/pure helpers (tests/test_av_glyph_tk_probe.py, pure stdlib)
levenshtein/cer/hl_ratio, container, to_bitmap/column_segments/normalize_glyph/trim_bottom/glyph_key,
TkAtlas exact/near/miss, decode_bitmap_line with gap spaces, score_line, bit_compare.

## Verdict
The audit's glyph-atlas bet does NOT transfer to Tk-rendered pixels through a fixed-size atlas with
bitmap hashing: the Tk/Windows GDI renderer's subpixel AA and per-context hinting make even a Tk-derived
atlas unreliable (≤50% glyph hit-rate, CER high).  OCR (Tesseract, T-596/T-599/T-600) remains the working
text route for Tk windows; the atlas remains useful only for identical rasteriser output (T-618 PIL
renders).  No runtime wiring; synthetic/own window only.

## Limitations
Own temp Tk window only; Segoe UI sizes 10/11/12 measured (Tk default and TkFixedFont not exercised
here), Windows 10 host, Tk 8.6.15; Tesseract baseline is whole-window `--psm 6` (not per-widget); the
first Tk atlas decoding attempt before the trim fix gave even lower numbers and is kept in the log
history; the atlas is built from isolated single-character labels (context-free), so a context-aware
multi-glyph atlas might differ but was not tested.
