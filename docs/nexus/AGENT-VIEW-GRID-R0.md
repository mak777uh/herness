# AGENT-VIEW-GRID-R0 — packed occupancy-grid codec (T-589)

**Status: R0 codec only, pure stdlib, no capture, no runtime wiring.** `core/agent_view_grid.py`:
`encode_grid(cells, cols=None, rows=None, max_colors=256, tolerance=48)` → document
`{schema: "agentview.grid.v1", cols, rows, palette: ["#rrggbb"…], idx_b64, edge_b64, max_err, bytes,
tolerance}`; `decode_grid(doc)` → `{cols, rows, grid[r][c]=[r,g,b], edges[r][c]=bool, edge_mask,
edge_count, color_count}`; `max_color_error(orig, decoded)`; `synthetic_ui_frame(64, 36)`.

## Layout
* Input cells: rows of `{r,g,b}` / `{r,g,b,edge}` dicts, rows of RGB lists, a flat list of RGB
  triples (→ 1 row) or flat cell dicts with explicit `cols`/`rows`. Colours 0..255; shape ≤ 128×128.
  Limiting notes: the optional per-cell `edge` input flag is informational only — the edge mask is
  recomputed from the quantised image.
* Palette: deterministic median-cut when the frame has more than `max_colors` distinct colours
  (box = largest channel range, median split, average colour), at most 256 entries; fewer colours
  are kept exactly. Nearest palette entry by max per-channel distance; ties broken by palette order.
* `idx_b64`: one uint8 palette index per cell (64×36 = 2304 bytes → 3072 base64 chars).
* `edge_b64`: one bit per cell, little-endian bit order; a cell is an edge when any 4-neighbour has a
  different palette index OR its colour error against its palette colour exceeds `tolerance`
  (default 48, max per-channel error accepted for the synthetic frame test).
* `bytes` = UTF-8 length of the compact JSON body (without `bytes` itself and without `tolerance`).

## Measured on the synthetic UI frame (lab/tasks/T-589-evidence/measure_grid.log)
64×36 frame, 30 colours, palette 30, max_err 0, 2034 edge bits, **bytes 3857 ≤ 4096** (whole JSON
document incl. `bytes`/`tolerance` also ≤ 4096), encode+decode ~21 ms. For comparison a stdlib PNG
of the same frame is 412 bytes (zlib is better at this size — the grid wins on direct per-cell and
edge access, not on bytes). A 1024-colour 32×32 gradient is quantised to a 256-entry palette with
max per-channel error within the 48 threshold; deterministic.

## Typed errors (`GridError.code`)
`GRID_EMPTY`, `CELL_INVALID` (bad cell type/fields), `CELL_RANGE` (component outside 0..255),
`SHAPE_INVALID` (ragged rows, count mismatch, >128×128, bad cols/rows), `PALETTE_LIMIT`
(max_colors outside 1..256), `SCHEMA_INVALID`, `B64_INVALID`, `PALETTE_INDEX_RANGE`,
`SHAPE_MISMATCH` (max_color_error).

## Tests (`tests/test_agent_view_grid.py`, 13 methods OK twice)
Document shape/schema/bytes, exact roundtrip when the palette fits (incl. edge mask), input forms
(dicts/flat/rows/RGB rows), determinism, >256-colour quantisation within threshold, max_colors
limit/validation, tolerance-controlled edges, hex+rgb palette decoding, 64×36 synthetic frame
≤4 KB with max_err 0, determinism of the frame, typed errors for every invalid-input class and
invalid document, decode validation, shape mismatch. Run:
`python -B -m unittest tests.test_agent_view_grid -v` → 13 tests OK.

## Limitations
R0 fixed-grid codec only; no capture, no OCR/vision, no runtime wiring; the "≤4 KB" budget is
demonstrated on the synthetic common-UI frame with ≤64 colours, not on arbitrary real screens
(noisy gradients exceed it: the 1024-colour test frame is ~5 KB); `synthetic_ui_frame` is a
synthetic fixture, not a measurement of real UIs.
