# T-589 AV-GRID — packed occupancy-grid codec (PASS)

**Verdict: PASS (R0 codec, pure stdlib, no capture/runtime wiring).** `core/agent_view_grid.py`:
`encode_grid` → `{schema agentview.grid.v1, cols, rows, palette (≤256 hex RGB, deterministic
median-cut), idx_b64 (uint8 palette index per cell), edge_b64 (4-neighbour difference / error bitmask),
max_err, bytes, tolerance}`; `decode_grid` → RGB grid + edge mask; `max_color_error`;
`synthetic_ui_frame(64, 36)`. Measured on the synthetic common-UI frame: 30 colours → palette 30,
max_err 0, 3857 bytes ≤ 4096 (whole JSON document also ≤ 4096), 2034 edge bits, ~21 ms; a stdlib PNG
of the same frame is 412 bytes (documented; grid wins on per-cell/edge access, not on bytes). A
1024-colour 32×32 gradient quantises to 256 colours within the 48/255 per-channel threshold,
deterministic. Typed `GridError.code`s: GRID_EMPTY, CELL_INVALID, CELL_RANGE, SHAPE_INVALID,
PALETTE_LIMIT, SCHEMA_INVALID, B64_INVALID, PALETTE_INDEX_RANGE, SHAPE_MISMATCH.

Tests: `python -B -m unittest tests.test_agent_view_grid -v` → Ran 13 tests OK rc0 twice
(lab/tasks/T-589-evidence/unittest.log, unittest-run2.log, measure_grid.log). Docs:
docs/nexus/AGENT-VIEW-GRID-R0.md.

Limitations: fixed-grid R0 only; no capture/OCR/runtime wiring; ≤4 KB demonstrated on the synthetic
frame with ≤64 colours, not on arbitrary noisy screens; the optional per-cell `edge` input flag is
ignored (mask recomputed); palette entries are "#rrggbb" strings (decode also accepts [r,g,b]).
