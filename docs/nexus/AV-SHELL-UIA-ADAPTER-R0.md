# AV-SHELL-UIA-ADAPTER-R0 — optional UIA enrichment of a pixel/OCR screen-shell state (T-615)

**Status: P1 code, pure stdlib, offline adapter; the pixel core never depends on UIA.**
`tools/av_shell_uia_merge.py` takes per-element pixel data (`events.jsonl`, a JSON list, or an
in-memory list) and an OPTIONAL managed-.NET UIA tree (`agentview.uia-tree.v1` produced by
`tools/av_uia_tree.py` from the T-604 probe, or a raw probe JSON which is parsed through the same
module) and returns a merged state.  With no UIA document the state is returned unchanged
(passthrough, `uia_enabled: false`, `source_layer: "pixel"`).

## Inputs (app-agnostic)
* pixel elements: `{eid, rect_px:[x,y,w,h], text, source: "ocr"|"pixel"}` (+ anything else kept).  `rect`,
  `bounds` and `name` are accepted as aliases; elements without geometry are ignored.  `events.jsonl`
  rows whose dict (or `element`/`pixel`/`data`/`payload` sub-dict) carries a rect are read; other event rows
  (capture/note without geometry) are skipped.  Duplicate `eid`s get a `#n` suffix — nothing is dropped.
* UIA tree: `nodes[{id, role ("button"/"edit"/"text"/"pane"/…), role_raw, control_type, name,
  automation_id, bounds, patterns[{kind, available?, is_read_only?}], source_layer:"uia"}]`.

## Merge algorithm (deterministic, order-independent)
1. Candidates: named, non-Window UIA nodes with 4-number `bounds`.  `Window` nodes are skipped
   (`skipped_windows`), unnamed nodes and nodes without bounds are skipped (`skipped_unnamed`, `skipped[]`).
2. For every (candidate node, pixel element) pair compute IoU of `bounds` and `rect_px`.
   `iou(a,b) = area(intersection) / area(union)` rounded to 6 decimals; degenerate rect -> 0.0.
3. Sort candidates by `(−IoU, uia id, pixel eid)`; greedily match one-to-one: a node matches a pixel
   element when `IoU >= threshold` (default **0.5**; the 0.3–0.5 band is the caller's choice — e.g.
   `--threshold 0.3` — lower values trade precision for recall as OCR boxes are noisy).
4. Matched pixel element (enriched in place, never removed):
   `uia = {name, role, automation_id, patterns, role_raw, control_type, class_name, bounds, match_iou,
   uia_id}`, `uia_source_layer = "uia"`, `uia_match_iou = IoU`.  When the UIA name is non-empty and
   differs from the pixel/OCR text, **`text` becomes the UIA name** (preferred over noisy OCR: e.g.
   OCR "Sove" → UIA "Save"), the original text is preserved in `ocr_text` for audit, and the
   difference is appended to `conflicts[]` (`{eid, ocr_text, uia_name, uia_id, iou}`).  When the texts
   are equal no conflict is recorded and `ocr_text` is not added.  The `source` stays as it was (the
   element is still a pixel/OCR element, just enriched).
5. Unmatched candidate nodes are ADDED as new elements: `{eid:"uia-<uia id>", rect_px: uia bounds,
   text: uia name, ocr_text: null, source:"uia", uia:{…, match_iou: null}, uia_source_layer:"uia"}`.
   Pixel elements with no UIA match are untouched and kept (`source` unchanged).

Output: `agentview.shell-uia-merged.v1` `{schema, source_layer: "pixel+uia"|"pixel", uia_enabled,
threshold, elements[], stats:{matched, added, conflicts, skipped_windows, skipped_unnamed,
candidates}, conflicts[], skipped[]}`.  The merged state lists elements in canonical eid order
(pixel elements sorted by eid, then added UIA elements in node order); results do not depend on the
input order and inputs are deep-copied (never mutated).

## CLI
```
python -B tools/av_shell_uia_merge.py --uia <uia-findings.json> [--events events.jsonl | --pixels pixels.json]
                                    [--threshold 0.5] [--out <dir>]
python -B tools/av_shell_uia_merge.py --synthetic [--uia <uia-findings.json>]     # built-in demo set
```
`--out <dir>` writes `merged.json` + `merged.md` (table + conflicts + skipped); JSON printed to stdout.
No UIA (`--uia` omitted) → passthrough.  No capture, input, network or GUI use.

## Measured on the synthetic pixels + retained T-604 UIA artifact (lab/tasks/T-615-evidence/)
`--synthetic --uia lab/tasks/T-604-evidence/uia-native-findings.json`: rc0; stats
`{matched: 3, added: 0, conflicts: 3, skipped_windows: 1, skipped_unnamed: 0, candidates: 3}`.
OCR `Export saved. Inv0ice 2O26.` → UIA `Export saved. Invoice 2026.` (aid 542379366);
`Sove` → `Save` (413139116); `typed-vаlue` → `typed-value` (72362858); `px-title` (Window) untouched;
`px-unmatched` ("watermark", source pixel) kept untouched.  The Window node was skipped.

## Tests (`tests/test_av_shell_uia_merge.py`, 13 methods OK twice)
IoU exact/disjoint/partial/degenerate; exact-match enrichment with uia fields/patterns and conflict;
same text → no conflict; threshold control (0.4 match at 0.3, passthrough at 0.5, invalid threshold
raises); no-UIA passthrough (and empty tree); unmatched nodes added (source uia, bounds) and pixel-only
kept; Window/unnamed/no-bounds skipped; one-to-one highest-IoU tie-break and determinism regardless of
order; multiple conflicts; deep-copy/inputs untouched; events.jsonl + pixels file loaders + duplicate
eids; markdown + CLI synthetic/artifact run and CLI passthrough; artifact tests with the real T-604
findings (3 matched, 3 conflicts, Window skipped, automations ids, unmatched pixel untouched).

## Limits
UIA is an optional enrichment hint; the pixel/OCR core runs without UIA.  Matching is purely geometric
(IoU of rectangles) — no text similarity; a wrongly overlapping distinct element above threshold can
steal a match (caller may raise the threshold).  UIA names replace OCR text only when non-empty; the
original stays in `ocr_text`.  `app-agnostic`: no application-specific logic; the synthetic demo pixels
are not real OCR output.  On this host UIA nodes surface as named Panes without Invoke/Value patterns
(T-604), so `patterns` will usually be empty.  No runtime wiring, capture or input.