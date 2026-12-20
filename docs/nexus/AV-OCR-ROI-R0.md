# OCR ROI/preprocessing R0 — small button failures remain (T-605)

**Status: PARTIAL / real negative result: none of 360 tested ROI OCR variants fixes the small-button failures reliably.** This is a measured preprocessing attempt, not a success or runtime fix. We read only **saved T-600 PNGs**. No new screenshots, external apps, GUI input, network, new OCR model, or actual Save actions. [Raw result JSON](<../../lab/tasks/T-605-evidence/roi-results.json>) · [exact baseline-versus-ROI table](<../../lab/tasks/T-605-evidence/baseline-vs-roi.md>) · [real logs and retained processed images](<../../lab/tasks/T-605-evidence/>).

## Actual scope and failure numbers

T-600 matrix manifest was hash-pinned before processing. **Six** distinct frozen size-10 PNGs (3 fonts × 2 themes) were rerun for **both** `eng` and `eng+rus` with the corresponding English and Russian original button references. **6 preprocessing × 5 PSM = 30 native jobs per image → 180 ROI jobs**, against **180 whole-image baseline rows**. Every actual job succeeded in producing stdout, including empty, garbage or punctuation-only stdout; no engine errors, no invented OCR content.

A fixed pre-OCR ROI **`(x=0,y=90,x=300,y=190)` of original 880×190** was used for *all* cases—not edge-found from OCR or chosen per wrong result, and not a button-bounds detector. It targets the lower-left area where the Tk fixture renders the button, with generous blank margin. **It removes the caption from the crop**; in real apps with text below or to the left, this cut can lose content. Cropping is an experimental assumption, not safe generic OCR. Whole-client baseline scores and ROI-only scores answer different questions and cannot be treated as fair crop-only accuracy gain without this crop baseline.

**All six size-10 button baselines are weak. 0/180 ROI/PSM observations have exact raw button CER=0 and zero exact button-token match even after displaying trim only; no PSM variant in any of the six transform families recovered the intended word.** At their best some first-line/no-stray-glyph PSM7 native/2x cases simply go from con/so/big fake punctuation to `a`/`NO`/`—` or empty. Those are not recognized button names. **Button word-bag recall=0 for every tested real ROI job.**

| Real saved T-600 source (all size10) | T-600 baseline raw output (full client) → button reference | Baseline raw whole-output button CER | ROI native PSM7 actual raw (line newline abridged) | ROI button raw CER | ROI button raw word recall |
|---|---|---:|---|---:|---:|
| Segoe UI light eng | `Export saved. Invoice 2026. / con \|` → `Save` | 8.750 | `a` | 0.750 | 0.000 |
| Segoe UI light eng+rus | `Export saved. Invoice 2026. / ‘Сохранить,` → `Сохранить` | 3.889 | `NO` | 1.000 | 0.000 |
| Segoe UI dark eng | label only → `Save` | 7.000 | `—` | 1.000 | 0.000 |
| Segoe UI dark eng+rus | label only → `Сохранить` | 3.222 | `—` | 1.000 | 0.000 |
| Consolas light eng | label `/ so` → `Save` | 8.000 | `—_—_—_—` | 2.250 | 0.000 |
| Consolas light eng+rus | valid Russian word → `Сохранить` | 3.667 | `—_———` | 1.000 | 0.000 |
| Consolas dark eng | label only → `Save` | 6.500 | empty | 1.000 | 0.000 |
| Consolas dark eng+rus | label only → `Сохранить` | 3.222 | empty | 1.000 | 0.000 |
| Times light eng | label only → `Save` | 6.500 | `_—_—_—` | 2.000 | 0.000 |
| Times light eng+rus | label only → `Сохранить` | 3.222 | `—` | 1.000 | 0.000 |
| Times dark eng | label only → `Save` | 6.750 | empty | 1.000 | 0.000 |
| Times dark eng+rus | label only → `Сохранить` | 3.333 | empty | 1.000 | 0.000 |

Exact raw baseline and ROI strings (line breaks and all extra glyphs) are in the [comparison table](<../../lab/tasks/T-605-evidence/baseline-vs-roi.md>). A whole-client T-600 output includes the caption plus button. It can yield low recall or CER when the button isn't detected; clipping makes the extra glyphs more obvious but does not cure them. Even `—` vs two-char `NO` gives different scores; **word recall alone can rate nonsense `NO` equal to the same empty/other failures, hence exact text and CER are essential**. 2/12 Russian baseline hits by word bag are artifacts of extra leading `‘` or comma; not a preprocessing success either. This table is not a comparison to human-button quality at other sizes. No claim of universal threshold/tuning optimality: 75 distinct configurations (6 transforms × 5 PSM) over 12 original cases; no OCR repair, whitelists, language hybrid, segmentation or model training attempted.

## What was run + processed PNGs

[Driver](<../../tools/av_ocr_roi.py>) calls temp **Pillow 13.0.0** and native **Tesseract 5.4.0.20240606** with fixed CLI `tesseract.exe <processed ROI PNG> stdout -l eng|eng+rus --oem 3 --psm <3|6|7|11|12>`. RGB crop for native/color transforms; real retained temp `eng` and `rus` traineddata from T-600. **Never a recapture and never substitute text inserted from filename**. Original retained PNG SHA checked against T-600 record; source files unchanged.

| Transform ID | PIL operation / processed mode |
|---|---|
| `native_roi` | Crop actual T-600 capture; RGB/no resampling, no threshold, no contrast change. |
| `lanczos2` / `lanczos3` | Crop, resize `2×` or `3×` with `Image.Resampling.LANCZOS`, RGB. 600×200 / 900×300. |
| `gray_contrast` | Crop, `ImageOps.grayscale`, `ImageOps.autocontrast(..., cutoff=1)`; L/mode grayscale. |
| `strong_th187_lanczos3` | Crop → 2× Lanczos RGB → grayscale threshold (≥187→255, otherwise 0) → 3× Lanczos, mode L. |
| `lanczos3_gray_th110` | Crop → 3× Lanczos RGB → grayscale threshold (≥110→255, otherwise 0), mode L. |

Every family has retained PNG in [the image folder](<../../lab/tasks/T-605-evidence/images/>) and a SHA-256 per real job in the raw JSON. Originals remain at their T-600 locations. The two threshold values are fixed experiment parameters, not learned/dynamic algorithms. Gray/contrast cannot magically recover contrast lost in already-captured 10px glyphs; thresholding may merge/erase detail. Scale/thresholded prints were fed unmodified to OCR, with no metric postprocessing.

**Actual timing scope:** table/JSON sample `ms` is the native CLI call including process setup and stdout I/O, *not* capture, preprocessing/Pillow save, model warmup, or UI operation. This run was one invocation per strategy/case, not robust latency repetitions and **not proof any variant is faster**. It took >65 seconds across 180 invocations, so the command was collected as a background job rc0. No timeouts or OCR fatal errors in [the actual results](<../../lab/tasks/T-605-evidence/roi-results.json>). Speed mean alone shouldn't select a broken read. Reruns need explicit isolated Pillow/Tesseract paths; no existing machine configuration modified.

## Usable conclusion / next bounded route

- **Fix at the semantic state layer, not forced transcription.** OCR did not recognize these button labels reliably either in place or after this ROI sweep. Small dark-pattern buttons (`Save` natively misspelled `con`, `so`, absent or garbage) are insufficient for consent/identity/effect decisions. Prefer scoped app APIs, known target accessibility from a working provider, or a broker/tool accepting verified structured intent and explicit permission. **No “OCR unavailable → blindly click approximate coordinates” fallback**, no retries against unknown effects, no invisible threshold retry loop.
- If a future UI test must inspect a button by pixels, research could choose a visible larger control and maintain a comparable whole-window baseline, record a **pre-registered ROI detector on rendered geometric metadata** rather than OCR text, and test PNG resampling/contrast on *both* light/dark/native and scaled dimensions. Don't erase or retry failed images to claim reliability. Real desktop applications, icon fonts, thin strokes, DPI, web/Electron, window occlusion and adversarial visuals remain **unmeasured** and are not promised to inherit either failure or success.
- T-605 remains **PARTIAL / no demonstrated fix**. An honest negative benchmark narrows design; it does not worsen or discharge any original task acceptance. [AV-OCR-SCALE-R0](AV-OCR-SCALE-R0.md) supplies earlier context; neither changes live inference behavior. Saved screenshots/tables intentionally kept; no real file or UI state modified.
