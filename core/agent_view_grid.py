"""T-589 AV-GRID — packed occupancy-grid codec (R0, pure stdlib, no capture).

A tiny projection of a 64x36 (or any <=128x128) colour grid:
  * palette of at most 256 RGB colours chosen deterministically (median-cut),
  * one uint8 palette index per cell, base64 encoded (``idx_b64``),
  * one edge bit per cell (4-neighbourhood difference: a cell is an "edge" when any of its
    up/down/left/right neighbours has a different quantised index or when the colour differs
    from the palette colour by more than the error threshold), packed into a bitmask (``edge_b64``),
  * ``bytes`` = serialised JSON size of the document (UTF-8), so a caller can budget it.

Encoding is deterministic: same input bytes -> identical JSON.  Decoding returns an RGB grid
(quantised to palette colours) and the edge mask; the maximum per-channel colour error is
bounded by the palette construction (see docs/nexus/AGENT-VIEW-GRID-R0.md).
"""
from __future__ import annotations

import base64
import json
from typing import Any, Iterable

GRID_SCHEMA = "agentview.grid.v1"
MAX_COLS, MAX_ROWS = 128, 128
MAX_PALETTE = 256
DEFAULT_TOLERANCE = 48  # max per-channel error accepted for the "common UI synthetic frame" test


class GridError(ValueError):
    def __init__(self, code: str, message: str = "", **ctx: Any):
        super().__init__(f"{code}: {message}" if message else code)
        self.code = code
        self.detail = {"code": code, "message": message, **ctx}

    def to_dict(self) -> dict[str, Any]:
        return dict(self.detail)


def _is_rgb_tuple(c: Any) -> bool:
    return isinstance(c, (list, tuple)) and len(c) == 3 and not isinstance(c[0], (list, tuple, dict))


def _rgb(c: Any) -> tuple[int, int, int]:
    if isinstance(c, dict):
        try:
            v = (int(c["r"]), int(c["g"]), int(c["b"]))
        except (KeyError, TypeError, ValueError):
            raise GridError("CELL_INVALID", f"cell dict needs integer r,g,b: {c!r}")
    elif isinstance(c, (list, tuple)) and len(c) == 3:
        try:
            v = (int(c[0]), int(c[1]), int(c[2]))
        except (TypeError, ValueError):
            raise GridError("CELL_INVALID", f"cell must contain integers: {c!r}")
    else:
        raise GridError("CELL_INVALID", f"cell must be {{r,g,b}} or [r,g,b], got {type(c).__name__}")
    if any(not (0 <= x <= 255) for x in v):
        raise GridError("CELL_RANGE", f"colour component outside 0..255: {v}")
    return v


def normalise(cells: Iterable[Any], cols: int | None = None, rows: int | None = None) -> tuple[int, int, list[tuple[int, int, int]]]:
    """Accept a list of {r,g,b} dicts/rows, rows of RGB, or a flat list of RGB triples."""
    items = list(cells)
    if not items:
        raise GridError("GRID_EMPTY", "cells must not be empty")
    if cols is not None or rows is not None:
        if cols is None or rows is None or cols <= 0 or rows <= 0:
            raise GridError("SHAPE_INVALID", f"cols/rows must both be positive ints, got {cols!r}x{rows!r}")
        if cols > MAX_COLS or rows > MAX_ROWS:
            raise GridError("SHAPE_INVALID", f"grid too large: {cols}x{rows} (max {MAX_COLS}x{MAX_ROWS})")
        if isinstance(items[0], dict) or _is_rgb_tuple(items[0]):
            flat = [_rgb(c) for c in items]
            if len(flat) != cols * rows:
                raise GridError("SHAPE_INVALID", f"expected {cols * rows} cells, got {len(flat)}")
            return cols, rows, flat
        # rows of RGB cells
        if len(items) != rows:
            raise GridError("SHAPE_INVALID", f"expected {rows} rows, got {len(items)}")
        out: list[tuple[int, int, int]] = []
        for r, row in enumerate(items):
            row = list(row)
            if len(row) != cols:
                raise GridError("SHAPE_INVALID", f"row {r} has {len(row)} cells, expected {cols}")
            out.extend(_rgb(c) for c in row)
        return cols, rows, out
    if any(c is None or isinstance(c, (int, float, str)) for c in items):
        raise GridError("CELL_INVALID", f"cell must be {{r,g,b}} or [r,g,b], got {type(items[0]).__name__}")
    # infer shape: a flat list of RGB triples -> 1-row grid; otherwise rows of cells
    if all(_is_rgb_tuple(c) for c in items) or all(isinstance(c, dict) and "r" in c for c in items):
        cols = len(items)
        if cols > MAX_COLS:
            raise GridError("SHAPE_INVALID", f"flat grid too wide: {cols}")
        return cols, 1, [_rgb(c) for c in items]
    rows_list = [list(r) for r in items]
    rows = len(rows_list)
    cols = len(rows_list[0]) if rows_list else 0
    if cols == 0 or rows == 0 or cols > MAX_COLS or rows > MAX_ROWS:
        raise GridError("SHAPE_INVALID", f"bad inferred shape {cols}x{rows}")
    if any(len(r) != cols for r in rows_list):
        raise GridError("SHAPE_INVALID", "ragged rows")
    flat = []
    for r in rows_list:
        flat.extend(_rgb(c) for c in r)
    return cols, rows, flat


# ---------------------------------------------------------------------------
# deterministic median-cut palette
# ---------------------------------------------------------------------------
def _pixel_index(c: tuple[int, int, int]) -> int:
    return (c[0] << 16) | (c[1] << 8) | c[2]


def _box_pixels(pixels: list[tuple[int, int, int]], box: list[int]) -> list[int]:
    return box


def median_cut(cols: int, rows: int, pixels: list[tuple[int, int, int]], max_colors: int = MAX_PALETTE) -> list[tuple[int, int, int]]:
    """Deterministic median-cut.  Boxes hold pixel indices; split the box with the largest channel range
    at its median (stable sort by (channel, pixel index)); repeat until ``max_colors`` boxes or all
    boxes are single-colour.  Palette colours are integer averages of each box, sorted by luminance/index."""
    uniq = sorted(set(pixels))
    if len(uniq) <= max_colors:
        return uniq
    boxes: list[list[int]] = [list(range(len(pixels)))]
    def stats(box: list[int]):
        rs = [pixels[i][0] for i in box]; gs = [pixels[i][1] for i in box]; bs = [pixels[i][2] for i in box]
        ranges = (max(rs) - min(rs), max(gs) - min(gs), max(bs) - min(bs))
        return ranges
    while len(boxes) < max_colors:
        ranges = [stats(b) for b in boxes]
        scores = [max(r) for r in ranges]
        best = max(range(len(boxes)), key=lambda i: (scores[i], -i))
        if scores[best] == 0:
            break
        box = boxes[best]
        ch = ranges[best].index(max(ranges[best]))
        ordered = sorted(box, key=lambda i: (pixels[i][ch], _pixel_index(pixels[i]), i))
        mid = len(ordered) // 2
        boxes[best] = ordered[:mid]
        boxes.append(ordered[mid:])
    palette = []
    for box in boxes:
        n = len(box)
        palette.append((sum(pixels[i][0] for i in box) // n, sum(pixels[i][1] for i in box) // n, sum(pixels[i][2] for i in box) // n))
    palette = sorted(set(palette))
    # unique palette entries preserve determinism; drop duplicates keeping order
    seen = set(); out = []
    for c in palette:
        if c not in seen:
            seen.add(c); out.append(c)
    return out


def _edge_mask(cols: int, rows: int, idx: list[int], pixels: list[tuple[int, int, int]], palette: list[tuple[int, int, int]], tolerance: int) -> int:
    """Bit i set when cell i is an edge: 4-neighbour difference in quantised index OR its colour
    error against the palette colour exceeds ``tolerance`` (per channel max)."""
    mask = 0
    for y in range(rows):
        for x in range(cols):
            i = y * cols + x
            c = pixels[i]
            p = palette[idx[i]]
            err = max(abs(c[0] - p[0]), abs(c[1] - p[1]), abs(c[2] - p[2]))
            edge = err > tolerance
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < cols and 0 <= ny < rows and idx[ny * cols + nx] != idx[i]:
                    edge = True
                    break
            if edge:
                mask |= (1 << i)
    return mask


def encode_grid(cells: Iterable[Any], *, cols: int | None = None, rows: int | None = None, max_colors: int = MAX_PALETTE,
                tolerance: int = DEFAULT_TOLERANCE) -> dict[str, Any]:
    """Encode a colour grid to {schema, cols, rows, palette[[r,g,b]…], idx_b64, edge_b64, bytes, max_err, tolerance}.
    cols/rows are optional when the shape can be inferred from rows of RGB cells or a flat list."""
    if max_colors < 1 or max_colors > MAX_PALETTE:
        raise GridError("PALETTE_LIMIT", f"max_colors must be 1..{MAX_PALETTE}")
    cols, rows, pixels = normalise(cells, cols, rows)
    palette_t = median_cut(cols, rows, pixels, max_colors)
    palette = list(palette_t)
    # map each pixel to its nearest palette entry (deterministic: first minimal by tuple order)
    idx: list[int] = []
    max_err = 0
    for c in pixels:
        best_i, best_d = 0, None
        for j, p in enumerate(palette):
            d = max(abs(c[0] - p[0]), abs(c[1] - p[1]), abs(c[2] - p[2]))
            if best_d is None or d < best_d:
                best_i, best_d = j, d
        idx.append(best_i)
        if best_d and best_d > max_err:
            max_err = best_d
    edge = _edge_mask(cols, rows, idx, pixels, palette, tolerance)
    idx_bytes = bytes(idx)
    edge_bytes_len = (cols * rows + 7) // 8
    # palette entries are compact hex strings "#rrggbb" (decode accepts lists too)
    palette_hex = ["#%02x%02x%02x" % p for p in palette]
    doc = {
        "schema": GRID_SCHEMA,
        "cols": cols, "rows": rows,
        "palette": palette_hex,
        "idx_b64": base64.b64encode(idx_bytes).decode("ascii"),
        "edge_b64": base64.b64encode(edge.to_bytes(edge_bytes_len, "little")).decode("ascii"),
        "max_err": max_err,
    }
    text = json.dumps(doc, separators=(",", ":"), ensure_ascii=True)
    doc["bytes"] = len(text.encode("utf-8"))
    doc["tolerance"] = tolerance
    return doc


def decode_grid(doc: dict[str, Any]) -> dict[str, Any]:
    """Decode an encoded grid document back to RGB rows + edge mask + stats.  Validates shape/limits."""
    if not isinstance(doc, dict) or doc.get("schema") != GRID_SCHEMA:
        raise GridError("SCHEMA_INVALID", "not an agentview.grid.v1 document")
    try:
        cols, rows = int(doc["cols"]), int(doc["rows"])
    except (KeyError, TypeError, ValueError):
        raise GridError("SCHEMA_INVALID", "cols/rows missing")
    if not (1 <= cols <= MAX_COLS and 1 <= rows <= MAX_ROWS):
        raise GridError("SHAPE_INVALID", f"bad grid shape {cols}x{rows}")
    palette = doc.get("palette")
    if not isinstance(palette, list) or not 1 <= len(palette) <= MAX_PALETTE:
        raise GridError("SCHEMA_INVALID", "palette must hold 1..256 RGB entries")
    pal = []
    for p in palette:
        if isinstance(p, str) and len(p) == 7 and p.startswith("#"):
            try:
                pal.append((int(p[1:3], 16), int(p[3:5], 16), int(p[5:7], 16)))
            except ValueError:
                raise GridError("SCHEMA_INVALID", f"bad palette hex colour {p!r}")
        else:
            pal.append(_rgb(p))
    try:
        idx_raw = base64.b64decode(doc["idx_b64"], validate=True)
        edge_raw = base64.b64decode(doc["edge_b64"], validate=True)
    except (KeyError, ValueError, TypeError):
        raise GridError("B64_INVALID", "idx_b64/edge_b64 must be valid base64")
    if len(idx_raw) != cols * rows:
        raise GridError("SHAPE_INVALID", f"idx has {len(idx_raw)} bytes, expected {cols * rows}")
    if any(i >= len(pal) for i in idx_raw):
        raise GridError("PALETTE_INDEX_RANGE", "idx references a palette entry beyond the palette")
    if len(edge_raw) != (cols * rows + 7) // 8:
        raise GridError("SHAPE_INVALID", "edge bitmask has wrong length")
    mask = int.from_bytes(edge_raw, "little")
    grid = [[list(pal[idx_raw[y * cols + x]]) for x in range(cols)] for y in range(rows)]
    edges = [[bool((mask >> (y * cols + x)) & 1) for x in range(cols)] for y in range(rows)]
    return {"cols": cols, "rows": rows, "grid": grid, "edges": edges, "edge_mask": mask,
            "edge_count": sum(1 for e in edges for v in e if v),
            "color_count": len(set(tuple(c) for row in grid for c in row))}


def max_color_error(original: Iterable[Any], decoded: dict[str, Any]) -> int:
    """Max per-channel absolute error between the original cells and the decoded RGB grid."""
    cols, rows, pixels = normalise(original)
    if (cols, rows) != (decoded["cols"], decoded["rows"]):
        raise GridError("SHAPE_MISMATCH", "decoded grid shape differs from original")
    worst = 0
    for y in range(rows):
        for x in range(cols):
            c, d = pixels[y * cols + x], decoded["grid"][y][x]
            worst = max(worst, abs(c[0] - d[0]), abs(c[1] - d[1]), abs(c[2] - d[2]))
    return worst


# ---------------------------------------------------------------------------
# synthetic frame for the size budget (common UI: title bar, toolbar, list rows, button blocks)
# ---------------------------------------------------------------------------
def synthetic_ui_frame(cols: int = 64, rows: int = 36) -> list[list[dict[str, Any]]]:
    """Deterministic synthetic UI-like frame (compact common-UI palette, <= 64 colours):
    dark title bar with text blocks, framed toolbar buttons, a list panel with alternating rows and
    separators, a bordered preview panel with a few highlighted cells, a bottom gradient band."""
    palette = [
        (246, 247, 249), (30, 41, 59), (226, 232, 240), (99, 102, 241), (129, 140, 248),
        (59, 130, 246), (37, 99, 235), (16, 185, 129), (239, 68, 68), (255, 255, 255),
        (243, 244, 246), (209, 213, 219), (224, 231, 255), (148, 163, 184), (196, 181, 253),
        (229, 231, 235), (219, 39, 119), (5, 150, 105), (180, 83, 9), (17, 94, 89),
        (22, 163, 74), (202, 138, 4), (3, 105, 161), (107, 114, 128), (55, 65, 81),
        (191, 219, 254), (254, 226, 226), (254, 249, 195), (220, 252, 231), (241, 245, 249),
        (15, 23, 42), (71, 85, 105), (203, 213, 225), (238, 242, 255),
    ]
    out: list[list[dict[str, Any]]] = []
    for y in range(rows):
        row = []
        for x in range(cols):
            k = 0
            if y < 3:
                k = 1 if not (x % 6 in (1, 2, 3) and y == 1) else 2
            elif 4 <= y <= 6 and 2 <= x <= 12:
                k = 3 if (x + y) % 2 else 4
            elif 4 <= y <= 6 and 14 <= x <= 24:
                k = 5 if x % 4 == 0 else (6 if x % 4 == 1 else (16 if x % 4 == 2 else 19))
            elif 4 <= y <= 6 and 26 <= x <= 30:
                k = 17 if y == 5 else 21
            elif 4 <= y <= 6 and 32 <= x <= 36:
                k = 18 if y == 5 else 22
            elif 8 <= y <= 24 and 2 <= x <= 40:
                k = 9 if (y // 2) % 2 == 0 else 10
                if (x == 2 or x == 40 or y == 8 or y == 24):
                    k = 2
                elif y % 2 == 0 and x > 4 and (x + y) % 3 == 0:
                    k = 11
                elif y in (11, 12, 15, 16, 19, 20) and x in (6, 7, 8):
                    k = 23
            elif 8 <= y <= 24 and 43 <= x <= 61:
                k = 12
                if x == 43 or x == 61 or y == 8 or y == 24:
                    k = 13
                elif 10 <= x <= 60 and 12 <= y <= 20 and (x + y) % 5 == 0:
                    k = 14
                elif 14 <= x <= 30 and 14 <= y <= 18 and (x % 3 == 0):
                    k = 26
            elif 27 <= y < 27 + 9:
                k = 25 + ((x + (y - 27)) % 9)
            elif y == 26:
                k = 15
            c = palette[k]
            row.append({"r": c[0], "g": c[1], "b": c[2]})
        out.append(row)
    return out


def roundtrip(cells: Iterable[Any], **kw: Any) -> dict[str, Any]:
    """encode → decode → max_color_error, for convenience/tests."""
    doc = encode_grid(cells, **kw)
    dec = decode_grid(doc)
    return {"doc": doc, "decoded": dec, "max_err": max_color_error(cells, dec)}
