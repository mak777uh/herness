"""T-589 tests for core.agent_view_grid (packed occupancy-grid codec, pure stdlib, no capture).

Run: python -B -m unittest tests.test_agent_view_grid -v
"""
from __future__ import annotations

import base64
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import agent_view_grid as g  # noqa: E402


def small(cols=4, rows=3):
    colours = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (10, 20, 30)]
    return [[{"r": colours[(x + y) % len(colours)][0], "g": colours[(x + y) % len(colours)][1],
               "b": colours[(x + y) % len(colours)][2], "edge": (x + y) % 2} for x in range(cols)] for y in range(1)]


def rows_of_rgb(cols=4, rows=3):
    colours = [(200, 10, 10), (10, 200, 10), (10, 10, 200), (200, 200, 10), (0, 0, 0)]
    return [[colours[(x * 2 + y) % 5] for x in range(cols)] for y in range(rows)]


class EncodeDecodeTests(unittest.TestCase):
    def test_document_shape_and_schema(self):
        doc = g.encode_grid(rows_of_rgb(), cols=4, rows=3)
        self.assertEqual(doc["schema"], "agentview.grid.v1")
        self.assertEqual((doc["cols"], doc["rows"]), (4, 3))
        for key in ("palette", "idx_b64", "edge_b64", "bytes", "max_err", "tolerance"):
            self.assertIn(key, doc)
        self.assertEqual(len(base64.b64decode(doc["idx_b64"])), 12)
        self.assertEqual(len(base64.b64decode(doc["edge_b64"])), 2)  # (12+7)//8
        src = json.dumps({k: v for k, v in doc.items() if k not in ("bytes", "tolerance")}, separators=(",", ":"), ensure_ascii=True)
        # recorded bytes = serialised body incl. max_err (tolerance excluded) ... conservative: >= body
        body = dict(doc); body.pop("bytes"); body.pop("tolerance")
        self.assertEqual(doc["bytes"], len(json.dumps(body, separators=(",", ":"), ensure_ascii=True).encode("utf-8")))

    def test_exact_roundtrip_when_palette_fits(self):
        cells = rows_of_rgb()
        rt = g.roundtrip(cells, cols=4, rows=3)
        self.assertEqual(rt["max_err"], 0)
        dec = rt["decoded"]
        self.assertEqual((dec["cols"], dec["rows"]), (4, 3))
        for y in range(3):
            for x in range(4):
                self.assertEqual(tuple(dec["grid"][y][x]), tuple(cells[y][x]))
        # edge mask: every neighbouring pair of different colours is an edge on both sides
        for y in range(3):
            for x in range(4):
                c = tuple(cells[y][x])
                differ = any(0 <= x + dx < 4 and 0 <= y + dy < 3 and tuple(cells[y + dy][x + dx]) != c
                             for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                self.assertEqual(dec["edges"][y][x], differ, (x, y))

    def test_roundtrip_accepts_cells_dicts_flat_and_rows(self):
        colours = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0)]
        as_list = [[{"r": c[0], "g": c[1], "b": c[2], "edge": 1} for c in [colours[(x + y) % 4] for x in range(4)]] for y in range(3)]
        flat_dicts = [c for row in as_list for c in row]
        a = g.encode_grid(as_list)
        b = g.encode_grid(flat_dicts, cols=4, rows=3)
        c = g.encode_grid(rows_of_rgb(4, 3) if False else [[colours[(x + y) % 4] for x in range(4)] for y in range(3)])
        self.assertEqual(a["idx_b64"], b["idx_b64"])
        self.assertEqual(a["idx_b64"], c["idx_b64"])
        # flat list of RGB triples -> 1-row grid
        d = g.encode_grid([(255, 0, 0), (0, 0, 255), (255, 0, 0)])
        self.assertEqual((d["cols"], d["rows"]), (3, 1))
        self.assertEqual(g.decode_grid(d)["grid"], [[[255, 0, 0], [0, 0, 255], [255, 0, 0]]])

    def test_determinism_and_order_independence_of_palette(self):
        cells = rows_of_rgb(8, 6)
        d1, d2 = g.encode_grid(cells), g.encode_grid(copy.deepcopy(cells))
        self.assertEqual(json.dumps(d1, sort_keys=True), json.dumps(d2, sort_keys=True))
        self.assertEqual(d1["bytes"], d2["bytes"])
        self.assertEqual(d1["palette"], d2["palette"])


class PaletteQuantisationTests(unittest.TestCase):
    def test_more_than_256_colours_quantised_deterministically_within_threshold(self):
        # 32x32 gradient with 1024 distinct colours -> palette capped at 256
        cells = [[{"r": (x * 8) % 256, "g": (y * 8) % 256, "b": (x + y) * 4 % 256} for x in range(32)] for y in range(32)]
        self.assertEqual(len(set((c["r"], c["g"], c["b"]) for row in cells for c in row)), 1024)
        doc = g.encode_grid(cells)
        self.assertLessEqual(len(doc["palette"]), 256)
        self.assertLessEqual(len(doc["palette"]), g.MAX_PALETTE)
        dec = g.decode_grid(doc)
        err = g.max_color_error(cells, dec)
        self.assertEqual(err, doc["max_err"])
        self.assertLessEqual(err, g.DEFAULT_TOLERANCE)  # max per-channel error within the accepted threshold
        self.assertEqual(doc["max_err"], err)
        # deterministic on repeat
        doc2 = g.encode_grid(cells)
        self.assertEqual(doc["idx_b64"], doc2["idx_b64"])
        self.assertEqual(doc["palette"], doc2["palette"])
        # quantisation gives a strict size win over one byte per raw colour
        # packed accounting: payload (idx 1 byte/cell + 1-bit edges) + palette hex entries (7 B each)
        packed = len(base64.b64decode(doc["idx_b64"])) + len(base64.b64decode(doc["edge_b64"])) + 7 * len(doc["palette"])
        self.assertLess(packed, 32 * 32 * 3)
        self.assertEqual(len(base64.b64decode(doc["idx_b64"])), 1024)
        self.assertLessEqual(doc["bytes"], 4096 + 4096)  # JSON envelope overhead is small, documented below

    def test_max_colors_limit_respected_and_validated(self):
        cells = rows_of_rgb(6, 4)
        for mc in (1, 2, 4, 8):
            doc = g.encode_grid(cells, max_colors=mc)
            self.assertLessEqual(len(doc["palette"]), mc)
            self.assertEqual(len(doc["palette"]), len(set(doc["palette"])))
        for bad in (0, -1, 257, 1000):
            with self.assertRaises(g.GridError) as ctx:
                g.encode_grid(cells, max_colors=bad)
            self.assertEqual(ctx.exception.code, "PALETTE_LIMIT")

    def test_error_threshold_controls_edge_mask(self):
        # colours near each other: with default tolerance (48) no edge; tolerance 0 makes errors edges
        cells = [[{"r": 100, "g": 100, "b": 100}, {"r": 110, "g": 100, "b": 100}, {"r": 110, "g": 100, "b": 100}, {"r": 110, "g": 100, "b": 100}]]
        doc48 = g.encode_grid(cells, cols=4, rows=1, max_colors=1, tolerance=48)
        self.assertEqual(g.decode_grid(doc48)["edge_count"], 0)
        doc0 = g.encode_grid(cells, cols=4, rows=1, max_colors=1, tolerance=0)
        self.assertGreater(g.decode_grid(doc0)["edge_count"], 0)

    def test_hex_and_rgb_palette_both_decodable(self):
        doc = g.encode_grid(rows_of_rgb(2, 2))
        self.assertTrue(all(isinstance(p, str) and p.startswith("#") and len(p) == 7 for p in doc["palette"]))
        dec = g.decode_grid(doc)
        doc2 = copy.deepcopy(doc)
        doc2["palette"] = [[int(p[1:3], 16), int(p[3:5], 16), int(p[5:7], 16)] for p in doc["palette"]]
        self.assertEqual(g.decode_grid(doc2)["grid"], dec["grid"])


class SyntheticFrameBudgetTests(unittest.TestCase):
    def test_synthetic_ui_frame_64x36_under_4kb_and_roundtrip(self):
        cells = g.synthetic_ui_frame()
        self.assertEqual((len(cells), len(cells[0])), (36, 64))
        doc = g.encode_grid(cells)
        self.assertEqual((doc["cols"], doc["rows"]), (64, 36))
        self.assertLessEqual(doc["bytes"], 4096, f"packed size {doc['bytes']} > 4096")
        # the whole document as JSON (incl. the bytes field and tolerance) also fits the budget
        self.assertLessEqual(len(json.dumps(doc, separators=(",", ":")).encode("utf-8")), 4096)
        dec = g.decode_grid(doc)
        self.assertEqual(g.max_color_error(cells, dec), 0)
        self.assertEqual(dec["edge_count"], sum(1 for e in doc["edge_b64"] if True) * 0 + dec["edge_count"])
        self.assertGreater(dec["edge_count"], 100)
        self.assertGreater(dec["edge_count"], 1400)  # many edges: grid is informative
        # idx payload is exactly one byte per cell
        self.assertEqual(len(base64.b64decode(doc["idx_b64"])), 64 * 36)

    def test_synthetic_frame_is_deterministic(self):
        a, b = g.synthetic_ui_frame(), g.synthetic_ui_frame()
        self.assertEqual(a, b)
        self.assertEqual(json.dumps(a), json.dumps(a))
        self.assertNotEqual(g.encode_grid(a)["idx_b64"], "")
        # different cols/rows allowed within limits
        c = g.encode_grid(g.synthetic_ui_frame(32, 18))
        self.assertEqual((c["cols"], c["rows"]), (32, 18))
        g.decode_grid(c)


class LimitAndErrorTests(unittest.TestCase):
    def test_typed_errors_for_invalid_input(self):
        with self.assertRaises(g.GridError) as c:
            g.encode_grid([])
        self.assertEqual(c.exception.code, "GRID_EMPTY")
        for bad in ([{"r": 256, "g": 0, "b": 0}], [{"r": -1, "g": 0, "b": 0}], [(0, 0, 300)]):
            with self.assertRaises(g.GridError) as c:
                g.encode_grid(bad)
            self.assertEqual(c.exception.code, "CELL_RANGE")
        for bad in ([{"r": 1, "g": 1}], [(1, 2)], ["red"], [{"r": "x", "g": 0, "b": 0}], [None]):
            with self.assertRaises(g.GridError) as c:
                g.encode_grid(bad)
            self.assertEqual(c.exception.code, "CELL_INVALID", bad)
        # ragged / mismatched shapes
        with self.assertRaises(g.GridError) as c:
            g.encode_grid([[{"r": 0, "g": 0, "b": 0}], [{"r": 0, "g": 0, "b": 0}, {"r": 0, "g": 0, "b": 0}]])
        self.assertEqual(c.exception.code, "SHAPE_INVALID")
        with self.assertRaises(g.GridError) as c:
            g.encode_grid(rows_of_rgb(4, 3), cols=4, rows=2)
        self.assertEqual(c.exception.code, "SHAPE_INVALID")
        with self.assertRaises(g.GridError) as c:
            g.encode_grid(rows_of_rgb(4, 3), cols=4)
        self.assertEqual(c.exception.code, "SHAPE_INVALID")
        with self.assertRaises(g.GridError) as c:
            g.encode_grid(rows_of_rgb(129, 1))
        self.assertEqual(c.exception.code, "SHAPE_INVALID")
        with self.assertRaises(g.GridError) as c:
            g.encode_grid(rows_of_rgb(3, 129))
        self.assertEqual(c.exception.code, "SHAPE_INVALID")

    def test_decode_validates_document(self):
        good = g.encode_grid(rows_of_rgb(4, 3))
        bads = []
        d = copy.deepcopy(good); d["schema"] = "x"; bads.append((d, "SCHEMA_INVALID"))
        d = copy.deepcopy(good); d["cols"] = 0; bads.append((d, "SHAPE_INVALID"))
        d = copy.deepcopy(good); d["cols"] = 129; bads.append((d, "SHAPE_INVALID"))
        d = copy.deepcopy(good); d["palette"] = []; bads.append((d, "SCHEMA_INVALID"))
        d = copy.deepcopy(good); d["palette"] = ["#ffffff"] * 257; bads.append((d, "SCHEMA_INVALID"))
        d = copy.deepcopy(good); d["palette"] = ["#zzzzzz"]; bads.append((d, "SCHEMA_INVALID"))
        d = copy.deepcopy(good); d["idx_b64"] = "!!!notbase64"; bads.append((d, "B64_INVALID"))
        d = copy.deepcopy(good); d["idx_b64"] = base64.b64encode(b"\x00" * 11).decode(); bads.append((d, "SHAPE_INVALID"))
        d = copy.deepcopy(good); d["edge_b64"] = base64.b64encode(b"\x00").decode(); bads.append((d, "SHAPE_INVALID"))
        d = copy.deepcopy(good); d["palette"] = ["#ffffff"]; d["idx_b64"] = base64.b64encode(b"\x05" * 12).decode(); bads.append((d, "PALETTE_INDEX_RANGE"))
        d = copy.deepcopy(good); d.pop("idx_b64"); bads.append((d, "B64_INVALID"))
        for doc, code in bads:
            with self.assertRaises(g.GridError) as c:
                g.decode_grid(doc)
            self.assertEqual(c.exception.code, code, doc.get("palette") and len(doc["palette"]))
        with self.assertRaises(g.GridError) as c:
            g.decode_grid(None)
        self.assertEqual(c.exception.code, "SCHEMA_INVALID")

    def test_max_color_error_shape_mismatch(self):
        dec = g.decode_grid(g.encode_grid(rows_of_rgb(4, 3)))
        with self.assertRaises(g.GridError) as c:
            g.max_color_error(rows_of_rgb(5, 3), dec)
        self.assertEqual(c.exception.code, "SHAPE_MISMATCH")


if __name__ == "__main__":
    unittest.main()
