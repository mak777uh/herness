# T-618 EXP-GLYPH — glyph atlas + render-and-verify at 10 pt (PASS, positive on own-rendered lines; caveats)

**Verdict: PASS (experiment done, hypothesis supported on the rendered control lines, honest caveats).**
`tools/av_glyph_atlas.py`: pure-stdlib atlas (exact bitmap hash + near Hamming lookup), column-
projection segmentation, gap-based word spaces, CER/accuracy; Pillow render of control lines (Segoe UI
Regular, 10 pt = 13 px, solid background) — no screen capture, no Tk input.  Atlas 149 glyphs (ASCII +
Cyrillic incl. Ё/ё), missing 0.  Measured: 4 control lines, 54 expected glyphs, 54 hits, exact 54, near 0,
misses 0 → hit-rate 1.0, mean CER 0.0, accuracy 1.0, ns/line
mean 1895975 (~1895.97 µs); render-and-verify of every decoded line is pixel-exact
("Export saved. Invoice 2026.", "Save", "Status: OK (100%)", "Invoice 2026").  Note: the first run decoded
correct letters but missed spaces (CER 0.078) — space threshold tuned to the measured gap distribution
(letter gaps 1–2 px vs space gaps 5–6 px at 13 px).  Tests: tests/test_av_glyph_atlas.py 15 methods OK x2
(pure stdlib core on tiny synthetic bitmaps + optional Pillow live tests incl. Cyrillic and wrong-
hypothesis detection in render-and-verify).  Docs docs/nexus/AV-GLYPH-ATLAS-R0.md; evidence
lab/tasks/T-618-evidence/ (glyph-report.json, glyph-run.log, unittest.log, unittest-run2.log).
Limitations: positive only for identical rasterisation (same font/size/anti-aliasing/solid background);
real-screen ClearType/DPI/other fonts untested and likely to drop exact-hit rate; near-match path not
exercised on real captures; Tk-vs-PIL anti-aliasing difference not directly compared (both map 10 pt
to 13 px); not a general screen OCR replacement — OCR baseline T-600 remains the fallback for arbitrary
screens; no runtime wiring.