"""T-618 tests for tools/av_glyph_atlas.py — pure stdlib core on tiny synthetic bitmaps (+ optional PIL live).

Run: python -B -m unittest tests.test_av_glyph_atlas -v
"""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import av_glyph_atlas as g  # noqa: E402

GLYPH_A = ["0110", "1001", "1111", "1001", "1001"]
GLYPH_B = ["1110", "1001", "1110", "1001", "1110"]
GLYPH_C = ["0111", "1000", "1000", "1000", "0111"]


def tiny_atlas():
    a = g.Atlas()
    a.add("A", GLYPH_A); a.add("B", GLYPH_B); a.add("C", GLYPH_C)
    return a


class CoreTests(unittest.TestCase):
    def test_normalize_trims_empty_rows_and_columns(self):
        padded = ["00000", "00110", "01001", "01111", "01001", "01001", "00000"]
        self.assertEqual(g.normalize_bitmap(padded), GLYPH_A)
        self.assertEqual(g.normalize_bitmap([]), [])
        self.assertEqual(g.normalize_bitmap(["000", "000"]), [])
        self.assertEqual(g.normalize_bitmap(GLYPH_A), GLYPH_A)

    def test_glyph_hash_is_stable_and_shape_sensitive(self):
        # glyph_hash works on the bitmap as given (shape prefix); normalize first for padding-insensitive equality
        padded = ["00000", "00110", "01001", "01111", "01001", "01001", "00000"]
        self.assertEqual(g.glyph_hash(GLYPH_A), g.glyph_hash(g.normalize_bitmap(padded)))
        self.assertNotEqual(g.glyph_hash(GLYPH_A), g.glyph_hash(padded))
        self.assertEqual(g.glyph_hash(GLYPH_A), g.glyph_hash(GLYPH_A))
        self.assertNotEqual(g.glyph_hash(GLYPH_A), g.glyph_hash(GLYPH_B))
        self.assertTrue(g.glyph_hash(GLYPH_A).startswith("4x5:"))
        self.assertEqual(g.glyph_hash([]), "empty")

    def test_atlas_exact_near_and_miss_lookup(self):
        a = tiny_atlas()
        self.assertEqual(len(a), 3)
        self.assertEqual(a.lookup(GLYPH_A), ("A", 0, "exact"))
        self.assertEqual(a.lookup_exact(["0" + x + "0" for x in GLYPH_B]), "B")
        # one flipped pixel -> near match, distance 1 (ties broken alphabetically)
        noisy = list(GLYPH_A)
        noisy[0] = "1110"
        ch, d, how = a.lookup(noisy)
        self.assertEqual((ch, d, how), ("A", 1, "near"))
        # beyond max_distance -> miss
        self.assertEqual(a.lookup(["11111", "10000", "10000", "10000", "10000"], max_distance=2), (None, 10 ** 6, "miss"))
        # empty bitmap never matches
        self.assertEqual(a.lookup([], max_distance=100)[0], None)
        # unknown glyph
        self.assertIsNone(a.lookup_exact(["1", "0", "1"]))

    def test_hamming_and_distance(self):
        self.assertEqual(g.hamming("0101", "0001"), 1)
        self.assertEqual(g.hamming("01", "010"), 3)
        self.assertEqual(g.distance(GLYPH_A, GLYPH_A), 0)
        self.assertEqual(g.distance(GLYPH_A, ["000" + r for r in GLYPH_A]), 0)  # normalised
        self.assertGreater(g.distance(GLYPH_A, ["1", "1"]), 1000)  # shape mismatch penalty
        self.assertEqual(g.distance([], []), 0)

    def test_projection_segmentation_splits_letters(self):
        # two glyphs on one row set separated by one blank column
        # two glyphs on one bitmap with one blank column between them
        rowset = [a + "0" + b for a, b in zip(GLYPH_A, GLYPH_B)]
        segs = g.segment_columns(rowset)
        self.assertEqual(segs, [(0, 4), (5, 9)])
        crops = g.split_segments(rowset, segs)
        self.assertEqual(crops, [GLYPH_A, GLYPH_B])
        self.assertEqual(g.segment_columns([]), [])
        self.assertEqual(g.segment_columns(["000", "000"]), [])
        # single column glyph
        self.assertEqual(g.segment_columns(["1", "1"]), [(0, 1)])

    def test_word_split_and_gaps(self):
        # A, blank col, B, blank col, blank col, blank col, C
        blanks = ["0"] * 5
        row = [a + "0" + b + "0" + "0" + "0" + c for a, b, c in zip(GLYPH_A, GLYPH_B, GLYPH_C)]
        self.assertEqual(g.split_words(row), [(0, 9), (12, 16)])
        # reconstruct with known gap threshold: one space word gap
        segs = g.segment_columns(row)
        self.assertEqual(len(segs), 3)

    def test_reconstruct_reports_hits_and_misses(self):
        a = tiny_atlas()
        res = g.reconstruct([GLYPH_A, GLYPH_B, ["1", "0", "1"], GLYPH_C], a, max_distance=0)
        self.assertEqual(res["text"], "AB?C")
        self.assertEqual((res["hits"], res["misses"], res["total"]), (3, 1, 4))
        self.assertEqual(res["exact"], 3)
        self.assertEqual([d["how"] for d in res["details"]], ["exact", "exact", "miss", "exact"])

    def test_levenshtein_cer_accuracy(self):
        self.assertEqual(g.levenshtein("kitten", "sitting"), 3)
        self.assertEqual(g.levenshtein("", "abc"), 3)
        self.assertEqual(g.levenshtein("abc", ""), 3)
        self.assertEqual(g.cer("Save", "Save"), 0.0)
        self.assertAlmostEqual(g.cer("abcd", "abxd"), 0.25)
        self.assertAlmostEqual(g.char_accuracy("abcd", "abxd"), 0.75)
        self.assertEqual(g.cer("", ""), 0.0)
        self.assertEqual(g.cer("abc", ""), 1.0)

    def test_pt_to_px(self):
        self.assertEqual(g.pt_to_px(10), 13)
        self.assertEqual(g.pt_to_px(10, dpi=120), 17)
        self.assertEqual(g.pt_to_px(12, dpi=96), 16)

    def test_normalized_pixels_crop(self):
        self.assertEqual(g.normalized_pixels(["000", "011", "010", "000"]), ["11", "10"])
        self.assertEqual(g.normalized_pixels(["000", "000"]), [])
        self.assertEqual(g.normalized_pixels([]), [])

    def test_atlas_rejects_empty_bitmap(self):
        a = g.Atlas({"A": [], "B": ["000"]})
        self.assertEqual(len(a), 0)
        self.assertEqual(a.lookup_exact(GLYPH_A), None)


def _pil_available() -> bool:
    try:
        import PIL  # noqa: F401
        return True
    except Exception:
        return False


@unittest.skipUnless(_pil_available(), "Pillow not available")
class PilExperimentTests(unittest.TestCase):
    def test_live_experiment_renders_control_lines(self):
        rep = g.experiment(size_pt=10, lines=["Export saved. Invoice 2026.", "Save"])
        self.assertEqual(rep["status"], "DONE")
        self.assertEqual(rep["font"]["size_px"], 13)
        self.assertGreaterEqual(rep["font"]["glyphs"], 100)
        for line in rep["lines"]:
            self.assertEqual(line["decoded"], line["line"], line)
            self.assertEqual(line["hit_rate"], 1.0)
            self.assertEqual(line["cer"], 0.0)
            self.assertTrue(line["render_and_verify"]["exact_same_pixels"])
            self.assertEqual(line["render_and_verify"]["bit_accuracy"], 1.0)
            self.assertGreater(line["ns_per_line"], 0)
        self.assertTrue(rep["hypothesis_supported"])
        json.loads(json.dumps(rep))

    def test_render_and_verify_detects_wrong_hypothesis(self):
        font = rep_font = None
        for c in g.FONT_CANDIDATES:
            if Path(c).is_file():
                font = c; break
        if font is None:
            self.skipTest("no font file")
        img = g.render_line_image("Export saved. Invoice 2026.", font, 10)
        rows = g.image_to_rows(img)
        ok = g.render_and_verify(rows, "Export saved. Invoice 2026.", font, 10)
        self.assertTrue(ok["exact_same_pixels"])
        bad = g.render_and_verify(rows, "Export saved. Invoice 2027.", font, 10)
        self.assertFalse(bad["exact_same_pixels"])
        self.assertLess(bad["bit_accuracy"], 1.0)
        # CER of the wrong hypothesis
        self.assertGreater(g.cer("Export saved. Invoice 2026.", "Export saved. Invoice 2027."), 0.0)

    def test_atlas_supports_cyrillic(self):
        font = None
        for c in g.FONT_CANDIDATES:
            if Path(c).is_file():
                font = c; break
        if font is None:
            self.skipTest("no font file")
        rep = g.experiment(font, 10, ["Проверка комнаты: Ошибка"])
        line = rep["lines"][0]
        self.assertEqual(rep["font"]["missing"], "")
        # Cyrillic decoding at 10 pt is measured (may be imperfect due to similar shapes); at least the atlas built
        self.assertGreater(rep["font"]["glyphs"], 120)
        self.assertGreater(line["hit_rate"], 0.8, line)

    def test_cli_writes_report(self):
        import tempfile
        with tempfile.TemporaryDirectory(prefix="t618-") as td:
            out = Path(td) / "r.json"
            proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT / "tools" / "av_glyph_atlas.py"), "--out", str(out)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
            self.assertEqual(proc.returncode, 0, proc.stderr[-300:])
            rep = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(rep["schema"], "agentview.glyph-experiment.v1")
            self.assertEqual(rep["status"], "DONE")


if __name__ == "__main__":
    unittest.main()
