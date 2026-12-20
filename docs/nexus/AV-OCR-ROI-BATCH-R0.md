# AV-OCR-ROI-BATCH-R0 — T-665 OCR bottleneck: batched-ROI vs per-ROI Tesseract (inventory gap 5)

**Status: measured experiment, PASS-worthy data, honest PARTIAL scope.** Question: can the ~200–400 ms
per-ROI Tesseract cost be cut by (B) compositing all ROIs of a frame into ONE PNG → ONE call, (C) a
better `--psm`, or (D) upscaling — without losing exact-match accuracy? Answer measured on **committed
fixture crops with known expected text**, 3 reps per variant per crop, tesseract 5.4.0 portable
(`dsh-t592-ocr`), `-l eng --oem 3`, wall-ms per CLI call (warm-up excluded).

## Crop sets (real evidence, expected strings from sibling reports)

- **t652-5frames**: `lab/tasks/T-652-evidence/run/crops/f{0..4}_{title,save,clear,check}_rgb.png`
  (20 crops, 4 ROIs × 5 frames of one own Tk window). Expected from `lab/tasks/T-652-evidence/run/ocr-topo-report.json`:
  title `Invoice export`, save `Save`, clear `Clear`, check `Auto-export`.
- **t664-runs**: `lab/tasks/T-664-evidence/run-{clean2,stealth,inject4}/s*_*_{title,caption}.png`
  (30 crops; only runs whose report.json shows ALL steps CONFIRMED, so the deterministic title chain
  `Invoice export → Export saved. Invoice 2026. → …2027. → Invoice export` is ground truth).
  Captions expected `Auto-export`.

**Known-hard cells kept for honesty:** `check`/`caption` = `Auto-export` scores **0/N under EVERY
variant** — the checkbox indicator glyph poisons exact match (T-652/T-658 established this; the live
path uses calibrated fuzzy/ink rules instead). They are excluded from "readable-cell" totals but
included in raw n/N.

## Results (lab/tasks/T-665-evidence/ocr-batch-results.json, 1002 timed calls + 4 negative controls)

### Variant A — baseline, one call per ROI, psm 6 (current approach)

| set | region | exact | ms mean / median |
|---|---|---|---|
| t652 | title | 15/15 | 311.0 / 286.2 |
| t652 | save | 15/15 | 302.2 / 309.6 |
| t652 | clear | 15/15 | 310.1 / 295.6 |
| t652 | check | 0/15 | 314.5 / 291.6 |
| t664 | title | 48/54 | 328.9 / 318.3 |
| t664 | caption | 0/33 | 294.7 / 260.5 |

**Per-frame cost (4 ROIs, t652): mean 1237.7 ms, median 1256.6, range 934–1575** (n=15 frame-reps).

### Variant B — batched composite, ONE call per frame

All 4 ROIs of a frame stacked vertically on white, 8 px separators → one tesseract call
(`-c tessedit_create_tsv=1`) → word boxes assigned to cells by y-centre, text joined per cell.
Composites: `T-665-evidence/composites/frame{0..4}.png`, raw TSVs `frame*_psm{6,11}.tsv`.

| psm | per-frame call ms mean / median | readable cells exact (title+save+clear) | check |
|---|---|---|---|
| 6 | **227.6 / 206.5** | **45/45** | 0/15 (same as baseline) |
| 11 | 261.6 / 257.2 | 45/45 | 0/15 |

**B psm6 = 5.4× less OCR wall-time per frame (227.6 vs 1237.7 ms mean) at identical accuracy** —
every cell that baseline reads exactly, the batch reads exactly; the known-hard check cell fails
identically (`T Auto-export`). Cell-splitting was exact in all 30 measured composites (5 frames × 3
reps × 2 psm). B was only defined for the t652 set — t664 crops are sequential states, not one frame.

### Variant C — psm sweep on single ROIs (psm 6 = variant A)

| psm | total exact /147 | notable | ms mean (all crops) |
|---|---|---|---|
| 6 | 93/147 | t664 title 48/54 — 6 fails all leading `‘` artifact (run-inject4) | ~315 |
| 7 | 93/147 | same 48/54 titles | ~330 |
| **11** | **99/147** | **t664 title 54/54** — sparse mode drops the stray quote; no losses elsewhere | ~335 |
| 12 | 99/147 | same accuracy as 11 | **~555 — 1.7× slower, rejected on time** |

### Variant D — upscale sweep (LANCZOS, psm 6; 1x = variant A)

| scale | total exact /147 | ms mean | note |
|---|---|---|---|
| 1x | 93/147 | ~315 | baseline |
| 2x | 93/147 | ~315 | no accuracy change, no time win |
| 3x | **63/147** | ~330 | **breaks t652 buttons**: `Save`/`Clear` read as `Save |`/`Clear |` → 30 exact losses. Upscaling small button crops is actively harmful here. |

### Negative control

Two blank PNGs (white 130×24, gray 64×30), psm 6, 2 reps each: **empty output, 0 expected-string
hits** (`T-665-evidence/negctl/`).

## Recommendation (both axes required)

- **B (batched composite, psm 6) WINS on the multi-ROI frame path**: ~5.4× faster per frame
  (227.6 vs 1237.7 ms mean) with identical exact-match on every readable cell. This directly attacks
  inventory gap 5: a changed frame with k ROIs costs ~230 ms once instead of ~310 ms × k. Caveats:
  measured on ONE layout (4 stacked single-line ROIs, similar heights); wider grids, two-line cells,
  or ROIs needing different preprocessing per cell are untested; per-cell text must be recovered via
  TSV word boxes (plain-text output has no boundaries — first probe run proved cell-splitting fails
  without TSV).
- **C psm 11 WINS on accuracy for single-line text ROIs** (t664 titles 54/54 vs 48/54) at ~equal
  time; adopt for title/status-line crops. psm 12 rejected (same accuracy, ~1.7× slower).
- **D: no free lunch** — 2x neutral, 3x harmful on small controls. Keep native resolution; the
  T-659 "2x needed for caption" finding does not generalise to these crops (caption exact-match
  fails at every scale anyway — it needs the T-658 geometry/fuzzy path, not more pixels).
- Per-ROI psm 6 remains correct for heterogeneous ROIs that need different preprocessing.

## Repro

```
python -B tools/av_ocr_batch_probe.py --out lab/tasks/T-665-evidence --reps 3            # full (~7 min, ~1000 calls)
python -B tools/av_ocr_batch_probe.py --out lab/tasks/T-665-evidence --reps 3 --only batch  # variant B only
```

Script asserts engine + `eng.traineddata` presence; merges partial `--only` runs into the same
results JSON. Offline: reads committed PNGs, spawns tesseract only; no capture/GUI/network.

## Limitations

- Fixture crops only (own Tk renders, Segoe UI); absolute ms will differ on real captures, but the
  *ratio* (1 call vs k calls) is structural.
- Batch tested on 4 vertically stacked ROIs of similar height; cell assignment by word y-centre
  assumes separators stay clean — dense/overlapping text or very different cell heights untested.
- `Auto-export` caption/check cells are exact-match-negative by design (indicator glyph); fuzzy
  matching is out of scope — batch preserves whatever raw text baseline would see.
- Timing excludes PNG encode and PIL work; composite construction is cheap but not free.
- t664 set has no natural frame grouping → variant B not measured there.
