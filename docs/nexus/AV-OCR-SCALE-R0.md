# Own Tk window OCR scale probe — T-600

**PASS for a real, bounded 36-render measurement slice, not general UI robustness.** A disposable **880×190** Tk client was rendered with **PrintWindow(PW_RENDERFULLCONTENT)** at 96 dpi, each bitmap saved, then **Tesseract CLI actually executed on the PNG**. Fonts were **Segoe UI, Consolas, Times**, sizes **10/14/20 Tk points**, **light `#edf2f7` / dark `#102132`**, and two bilingual selections **`eng` and `eng+rus`**. English-only requests rendered English; a real Russian label `Экспорт сохранён. Счёт 2026.` and button `Сохранить` were used when requesting `eng+rus`. Controls are real Tk `Label`/`Button` with actual fonts requested, plus a visibly different button surface in each theme. No rasterized text, image augmentation, clicks, synthetic input, other window capture, COM/UIA changes, or model calls.

## Result: label broadly readable, small button unreliable

All **36** scans were nonuniform, each had its own saved PNG; **all 36 raw outputs include the full label sentence**. This does NOT mean perfect OCR: no translation to a normalized 100% label accuracy. Raw whole-client scoring below preserves all real line breaks/concatenated button. **Only 14/36 raw button CERs equal zero** (all use `eng+rus`; six otherwise correctly spelled Russian buttons have a quote mark included). Actual English button misses:

- **Segoe UI 10 light `eng`:** recognized label, then **`con |`** for `Save`.
- **Consolas 10 light `eng`:** recognized label, then **`so`** for `Save`.
- **All three light/dark 10-point English renders:** detected extra punctuation between `2026.` and `Save`; Raw char-bag recall for the **label** is still 1.0. Score of the word ending in `|` is not silently trimmed.
- **Segoe UI/Consolas 10 dark:** the raw label word-bag recall is 1.0 but no separate button block; raw button CERs 7.0 / 6.5 include an extra punctuation mark before the label split. That punctuation exceeds the label reference length, so raw label CER itself can exceed 1 even though every label codepoint was recovered. Do not bake punctuation away or confuse with percentage accuracy. **A missed button can therefore not be read as safely absent in the application.**
- **Times 14 dark `eng`:** button misrecognized as `=`; **Times 10 dark `eng`:** leading `‘` before label, word recall 0.75. **Times 20 English** detects both lines; quote-like marks still count in raw CER. Russian text was visually recognized in bilingual passing cases, but not every requested mixed-language config gives a hit.

**36-row measured artifact table** (values generated from actual raw output by the [summarizer](<../../lab/tasks/T-600-evidence/summarize_and_repeat.py>); `|` below is really recognized text, escaped as `\|` in Markdown cell; CR/LF not printed). [Exact table](<../../lab/tasks/T-600-evidence/table.md>) · [Full raw results](<../../lab/tasks/T-600-evidence/matrix/ocr-scale-results.json>) · [All 36 screenshots and copy of results](<../../lab/tasks/T-600-evidence/T-600-matrix.zip>).

| Font | Tk size | Background | OCR lang | Actual recognized visible text (label / button) | Raw whole-output label CER | Raw label char / word recall | Raw whole-output button CER | ms median |
|---|---:|---|---|---|---:|---|---:|---:|
| Segoe UI | 10 | light | eng | `Export saved. Invoice 2026. / con \|` | 0.407 | 1.000 / 1.000 | 8.750 | 201.4 |
| Segoe UI | 10 | light | eng+rus | `Export saved. Invoice 2026. / ‘Сохранить,` | 1.357 | 0.571 / 0.250 | 3.889 | 224.5 |
| Segoe UI | 10 | dark | eng | `Export saved. Invoice 2026.` | 0.148 | 1.000 / 1.000 | 7.000 | 199.7 |
| Segoe UI | 10 | dark | eng+rus | `Export saved. Invoice 2026.` | 0.821 | 0.321 / 0.250 | 3.222 | 226.5 |
| Segoe UI | 14 | light | eng | `Export saved. Invoice 2026. / Save` | 0.370 | 1.000 / 1.000 | 8.250 | 215.3 |
| Segoe UI | 14 | light | eng+rus | `Export saved. Invoice 2026. / Сохранить` | 1.286 | 0.571 / 0.250 | 3.667 | 243.4 |
| Segoe UI | 14 | dark | eng | `Export saved. Invoice 2026. / Save` | 0.370 | 1.000 / 1.000 | 8.250 | 198.7 |
| Segoe UI | 14 | dark | eng+rus | `Export saved. Invoice 2026. / Сохранить` | 1.286 | 0.571 / 0.250 | 3.667 | 263.1 |
| Segoe UI | 20 | light | eng | `Export saved. Invoice 2026. / Save` | 0.370 | 1.000 / 1.000 | 8.250 | 214.4 |
| Segoe UI | 20 | light | eng+rus | `Export saved. Invoice 2026. / Сохранить` | 1.286 | 0.571 / 0.250 | 3.667 | 237.5 |
| Segoe UI | 20 | dark | eng | `Export saved. Invoice 2026. / Save` | 0.370 | 1.000 / 1.000 | 8.250 | 364.9 |
| Segoe UI | 20 | dark | eng+rus | `Export saved. Invoice 2026. / Сохранить` | 1.286 | 0.571 / 0.250 | 3.667 | 382.2 |
| Consolas | 10 | light | eng | `Export saved. Invoice 2026. / so` | 0.296 | 1.000 / 1.000 | 8.000 | 297.7 |
| Consolas | 10 | light | eng+rus | `Export saved. Invoice 2026. / Сохранить` | 1.286 | 0.571 / 0.250 | 3.667 | 289.6 |
| Consolas | 10 | dark | eng | `Export saved. Invoice 2026.` | 0.074 | 1.000 / 1.000 | 6.500 | 245.3 |
| Consolas | 10 | dark | eng+rus | `Export saved. Invoice 2026.` | 0.821 | 0.321 / 0.250 | 3.222 | 303.4 |
| Consolas | 14 | light | eng | `Export saved. Invoice 2026. / Save` | 0.370 | 1.000 / 1.000 | 8.250 | 269.4 |
| Consolas | 14 | light | eng+rus | `Export saved. Invoice 2026. / Сохранить` | 1.286 | 0.571 / 0.250 | 3.667 | 296.9 |
| Consolas | 14 | dark | eng | `Export saved. Invoice 2026. / Save` | 0.370 | 1.000 / 1.000 | 8.250 | 258.1 |
| Consolas | 14 | dark | eng+rus | `Export saved. Invoice 2026. / Сохранить` | 1.286 | 0.571 / 0.250 | 3.667 | 286.4 |
| Consolas | 20 | light | eng | `Export saved. Invoice 2026. / Save` | 0.370 | 1.000 / 1.000 | 8.250 | 199.8 |
| Consolas | 20 | light | eng+rus | `Export saved. Invoice 2026. / Сохранить` | 1.286 | 0.571 / 0.250 | 3.667 | 272.6 |
| Consolas | 20 | dark | eng | `Export saved. Invoice 2026. / Save` | 0.370 | 1.000 / 1.000 | 8.250 | 239.5 |
| Consolas | 20 | dark | eng+rus | `Export saved. Invoice 2026. / Сохранить` | 1.286 | 0.571 / 0.250 | 3.667 | 272.1 |
| Times | 10 | light | eng | `Export saved. Invoice 2026.` | 0.074 | 1.000 / 1.000 | 6.500 | 283.6 |
| Times | 10 | light | eng+rus | `Export saved. Invoice 2026.` | 0.821 | 0.321 / 0.250 | 3.222 | 215.3 |
| Times | 10 | dark | eng | `‘Export saved. Invoice 2026.` | 0.111 | 1.000 / 0.750 | 6.750 | 208.6 |
| Times | 10 | dark | eng+rus | `‘Export saved. Invoice 2026.` | 0.821 | 0.321 / 0.250 | 3.333 | 301.4 |
| Times | 14 | light | eng | `Export saved. Invoice 2026. / Save` | 0.370 | 1.000 / 1.000 | 8.250 | 256.8 |
| Times | 14 | light | eng+rus | `Export saved. Invoice 2026. / ‘Сохранить` | 1.321 | 0.571 / 0.250 | 3.778 | 270.7 |
| Times | 14 | dark | eng | `Export saved. Invoice 2026. / =` | 0.259 | 1.000 / 1.000 | 7.750 | 237.7 |
| Times | 14 | dark | eng+rus | `Export saved. Invoice 2026.` | 0.821 | 0.321 / 0.250 | 3.222 | 337.4 |
| Times | 20 | light | eng | `Export saved. Invoice 2026. / Save` | 0.370 | 1.000 / 1.000 | 8.250 | 289.2 |
| Times | 20 | light | eng+rus | `Export saved. Invoice 2026. / Сохранить` | 1.286 | 0.571 / 0.250 | 3.667 | 301.5 |
| Times | 20 | dark | eng | `Export saved. Invoice 2026. / Save` | 0.370 | 1.000 / 1.000 | 8.250 | 248.7 |
| Times | 20 | dark | eng+rus | `Export saved. Invoice 2026. / Сохранить` | 1.286 | 0.571 / 0.250 | 3.667 | 302.0 |

## Scoring, measurements and limits

- Whole-client OCR was split only at literal result; no letter fixes, OCR preprocessing or whitespace normalization. **Raw label CER = codepoint edit distance / 27-char English label** (30 codepoints for Russian); **Raw label char/word bag recall** is computed on all raw output against the label. Both ignore order for the bag; word recall recognizes genuine whitespace words. Button raw CER is over the whole output against component reference; can be **>1** on extra punctuation. Those values are not normalized percent accuracy. The real output table treats `\r\n` with a visual `/` for legibility; exact CRLF bytes are retained. For English 14px cases, tesseract’s 10 extra control edits against the label yield 0.370; Russian 30-codepoint label yields 1.286 because 38 edits on a 30-codepoint label include quote, line-wrap and button-separation extras. Do not equate the title or Russian-only OCR with success. Earlier in T-596 label-only on a manually isolated button produced 0.074; T-600 scores **whole client raw output**, which is stricter/different.
- **Native OCR timed from actual saved screenshots**, one warm-up excluded, then independent post-matrix replay with **3 measured native CLI calls per hash-verified PNG**. Table medians are from these later replay samples, not the first matrix invocation. No “fastest/worst theme” ranking with n=1 screen/profile: runtime may vary across process launches; larger image or font, language models and 10px UI can independently affect quality/time. [All replay outputs](<../../lab/tasks/T-600-evidence/repeat/repeat-timings.json>) identical to first run per configuration; [summary log](<../../lab/tasks/T-600-evidence/summary.log>) and [matrix log](<../../lab/tasks/T-600-evidence/matrix.log>) retain the actual invocation evidence. Timings span `Popen+communicate` including native process setup; **exclude Python/Pillow initialization, CLI version preflight, capture/rendering/hash/dwell/warmups and JSON serialization**. No user input or click time. No cross-library accuracy comparison.
- **Observed languages:** existing isolated Tesseract **5.4.0.20240606**, English + osd from T-592. Fetched official **tessdata_fast `rus.traineddata`** into same `%TEMP%/dsh-t592-ocr/portable/tessdata`; no global install. `eng+rus` runs are bilingual and Russian glyphs are present and returned by OCR; English-only was NOT measured against Russian text. The released hash-limited name alone isn't a signed pack; exact pinned SHA-256 are below. Fetched 2026-12-20 using public raw [rus data](https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/rus.traineddata); names/sources not used as instructions. No change to any runtime or profile settings.
- Fonts specified as native Tk family names at points: Label bold, Button regular; contrast retained by text/background. [Actual per-case observed families/fonts/styles/Dimensions](<../../lab/tasks/T-600-evidence/matrix/ocr-scale-results.json>). If fallback occurs, actual `label_actual_font` records requested family and needs a separate fallback-face check; this is one host/profile, not every installed named face. Client excludes **global title bar**, includes the button. No multi-monitor, other OS themes, arbitrary apps, animations, tooltip, OCR errors trigger behavioral failure tests, DPI sweep, or tool integration. **Do not use “first word looks right” as proof** for critical content, unique IDs, negative evidence or action. This real stress test is evidence of limitations, not fully reliable UI transcription.
- Reproducibility: first-party Python 3.13.15, Tk/Tcl 8.6.15, temporary **Pillow 13.0.0** and Tesseract binary below. [Driver](<../../tools/av_tk_ocr_matrix.py>) processes only its own 880×190 Tk handle via local PrintWindow/ctypes, rejects uniform/missing-language captures, has no user-input or external capture path. No OCR fallback to synthetic text output. Earlier unused filename `tools/av_ocr_scale.py` is **not the accepted executable**; use `tools/av_tk_ocr_matrix.py`.
- Provenance: Tesseract native exe SHA-256 `babb405f4366b480d02cd8ff2bac8d497170f6c1711ce6f3d5d8bf0fb7fa6ed9`; `eng.traineddata` `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2`; Russian pack **`e16e5e036cce1d9ec2b00063cf8b54472625b9e14d893a169e2b0dedeb4df225`**. Actual engine first line recorded in JSON. CLI is `tesseract.exe PNG stdout -l eng|eng+rus --oem 3 --psm 3`.
- [Matrix archive](<../../lab/tasks/T-600-evidence/T-600-matrix.zip>) self-contained with **36 distinct PNG captures, raw OCR-first result data, 3-run raw replay data and measured Markdown table**; 346,897 bytes PNG sum. [Raw primary JSON](<../../lab/tasks/T-600-evidence/matrix/ocr-scale-results.json>) retains real `raw_stdout` plus `raw_stdout_utf8_hex` to confirm exact control bytes; representative retained PNG hashes are included per JSON. [Regression tests](<../../tests/test_av_ocr_scale.py>) validate recorded output, raw scoring, small-control failures, archives. They inspect evidence; only the intentional probe above actually generates new screenshots/OCR.
