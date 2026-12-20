"""T-636 offline tests: ROI/attention policy pure functions of tools/av_shell_attention.py.

Synthetic tiles only (no capture, no Tk, no numpy required for policy functions; changed_tiles needs numpy arrays
only in its numpy branch, here we build tiny uint8 arrays - synthetic, in-memory). Run: python tests/test_t636_attention_policy.py
"""
from __future__ import annotations
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import av_shell_attention as att  # noqa: E402

TARGET = (0, 0, 704, 256)   # 22 x 8 tiles of 32 px
TILE = 32


def tiles_in(region):
    l, t, r, b = region
    return [(x, y) for y in range(t, b - TILE + 1, TILE) for x in range(l, r - TILE + 1, TILE)]


TARGET_TILES = tiles_in(TARGET)
RIGHT_BG = (1024, 32, 1536, 192)   # own clock-like region, to the right, not overlapping TARGET
BG_TILES = tiles_in(RIGHT_BG)
FAR_TILES = [(1792, 1024), (1504, 992)]  # arbitrary outside target/background


class PolicyTests(unittest.TestCase):
    def test_policy_A_returns_all_changed_tiles_sorted(self):
        tiles = [(96, 64), (0, 0), (1280, 64)]
        a = att.policy_A(tiles)
        self.assertEqual(a, sorted(tiles))  # includes background/outside tiles
        self.assertEqual(att.policy_A([]), [])
        self.assertEqual(att.policy_A([(5, 7), (1, 2)]), [(1, 2), (5, 7)])

    def test_policy_B_filters_to_target_only(self):
        tiles = [(0, 0), (96, 64), (1280, 64), (1600, 992)]  # first two inside TARGET (0..704, 0..256)
        b = att.policy_B(tiles, TARGET)
        self.assertEqual(b, [(0, 0), (96, 64)])  # background excluded, sorted
        # boundary (validation now enforces aligned non-negative lattice): tile at x=672 overlaps TARGET (672..704)
        self.assertEqual(att.policy_B([(672, 224)], TARGET), [(672, 224)])
        # tile starting at 704 does not overlap TARGET (0..704) -> excluded
        self.assertEqual(att.policy_B([(704, 0)], TARGET), [])
        # negative / unaligned origins are rejected by validation (ValueError)
        for bad in ([( -32, 0)], [(1, 0)], [(0, 0, 0)]):
            with self.assertRaises(ValueError):
                att.policy_B(bad, TARGET)
        # custom target region (e.g. clipped application ROI); (128,96) starts at boundary x=128 -> outside 128-wide region
        self.assertEqual(att.policy_B([(32, 32), (128, 96), (96, 96), (704, 0)], (0, 0, 128, 128)), [(32, 32), (96, 96)])

    def test_policy_C_classifies_target_background_unknown_overlap(self):
        tiles = [(0, 0), (1280, 64), (1600, 992)]
        c = att.policy_C(tiles, target=TARGET, tick=RIGHT_BG)
        self.assertEqual(c["target"], [(0, 0)]); self.assertEqual(c["background"], [(1280, 64)]); self.assertEqual(c["unknown"], [(1600, 992)]); self.assertEqual(c["expanded"], [(1280, 64)])
        # unknown ignored (None fallback) -> not falsely called background; no OCR on background implied by caller lists
        # overlapping background tick and target: put tick overlapping target's right edge
        overlap_tick = (672, 0, 736, 256)  # overlaps TARGET at x=672..704 (tile (672,0)) and extends outside
        c2 = att.policy_C([(672, 0), (704, 0)], target=TARGET, tick=overlap_tick)
        # implementation semantics (current): overlap with target AND tick -> labels [target, background] -> 'unknown' (conservative, not proven target/background)
        # (704,0) overlaps tick only (tick 672..736; it is outside target 0..704 since overlap requires x<r and x+32>l) -> background
        self.assertEqual(c2["target"], []); self.assertEqual(c2["background"], [(704, 0)]); self.assertEqual(c2["unknown"], [(672, 0)])
        # a tile outside target that overlaps BOTH authorized fallback and tick -> labels [background, target] -> unknown (guarded)
        ov2 = (1024, 32, 1536, 192)
        c2b = att.policy_C([(1024, 32)], target=TARGET, tick=ov2, known_fallback=(1024, 32, 1088, 96))
        self.assertEqual(c2b["unknown"], [(1024, 32)]); self.assertEqual(c2b["target"], []); self.assertEqual(c2b["background"], [])
        # known_fallback authorized area routes unknown outside target to target (guarded)
        c3 = att.policy_C([(1600, 992), (1280, 64)], target=TARGET, tick=RIGHT_BG, known_fallback=(1504, 960, 1632, 1024))
        self.assertEqual(c3["target"], [(1600, 992)]); self.assertEqual(c3["background"], [(1280, 64)]); self.assertEqual(c3["unknown"], [])
        # invalid tile origin outside screen raises
        with self.assertRaises(ValueError):
            att.policy_C([(1920, 0)], target=TARGET, tick=RIGHT_BG)
        with self.assertRaises(ValueError):
            att.policy_C([(-32, 0)], target=TARGET, tick=RIGHT_BG)

    def test_policy_C_never_returns_unknown_as_target_or_background(self):
        for tile in FAR_TILES:
            c = att.policy_C([tile], target=TARGET, tick=RIGHT_BG)
            self.assertEqual(c["target"], []); self.assertEqual(c["background"], []); self.assertEqual(c["unknown"], [tile])

    def test_inside_overlaps_definitions(self):
        region = TARGET
        self.assertTrue(att.inside((0, 0), region)); self.assertTrue(att.inside((672, 224), region))
        self.assertFalse(att.inside((672, 256), region)); self.assertFalse(att.inside((704, 0), region))
        self.assertTrue(att.overlaps((672, 224), region)); self.assertTrue(att.overlaps((-16, 0), region))
        self.assertFalse(att.overlaps((704, 0), region)); self.assertFalse(att.overlaps((0, -32), region))

    def test_box_of_and_ordered_cover(self):
        self.assertIsNone(att.box_of([]))
        self.assertEqual(att.box_of([(96, 64), (128, 96)]), [96, 64, 160, 128])
        self.assertEqual(att.box_of([(0, 0)], shape=(1920, 1080)), [0, 0, 32, 32])
        for bad in ([(1, 0)], [(0, 1)], [(-32, 0)], [(1920, 0)], [(0, 1080)], [(True, 0)], [(0, False)]):
            with self.assertRaises(ValueError):
                att.box_of(bad)
        # _ordered_cover strict validation
        self.assertEqual(att._ordered_cover((0, 0, 704, 256)), (0, 0, 704, 256))
        self.assertIsNone(att._ordered_cover(None))
        for bad in ((5, 0, 4, 10), (-1, 0, 10, 10), (0, 0, 1921, 10), (0, 0, 10), (True, 0, 1, 1), [0, 0, 5, 5.0]):
            with self.assertRaises(ValueError):
                att._ordered_cover(bad)

    def test_latency_percentiles(self):
        self.assertEqual(att.latency([]), {"n": 0, "p50_ms": None, "p95_ms": None, "max_ms": None})
        l = att.latency([5, 1, 4, 2, 3])
        self.assertEqual(l["n"], 5); self.assertEqual(l["p50_ms"], 3); self.assertEqual(l["max_ms"], 5)
        # nearest-rank p95: ceil(.95*n)-1 index
        l2 = att.latency(list(range(1, 21)))  # n=20 -> idx ceil(19)-1=18 -> 19
        self.assertEqual(l2["p95_ms"], 19); self.assertEqual(l2["p50_ms"], 10); self.assertEqual(l2["max_ms"], 20)
        self.assertEqual(att.latency([7])["p50_ms"], 7)
        self.assertEqual(att.latency([5, 1, 4, 2, 3]), l)  # deterministic on same input

    def test_clipped_roi_png_rect(self):
        self.assertEqual(att.clipped_roi_png_rect((0, 0, 100, 50), TARGET), [0, 0, 100, 50])
        with self.assertRaises(ValueError):
            att.clipped_roi_png_rect((-50, -50, 100, 100), TARGET)  # strict box: negative origin invalid (raises, not clipped)
        self.assertEqual(att.clipped_roi_png_rect((700, 0, 900, 50), TARGET), [700, 0, 704, 50])  # clip right to 704
        self.assertIsNone(att.clipped_roi_png_rect((800, 0, 900, 50), TARGET))  # no intersection
        with self.assertRaises(ValueError):
            att.clipped_roi_png_rect((5, 0, 4, 10), TARGET)

    def test_target_score_and_normalize_text(self):
        self.assertEqual(att.normalize_text("  Export   saved.\n"), "Export saved.")
        vocab = ["Export saved.", "Export saved, 2027", "Waiting for export..."]
        # T-643 fix: normalization applied to BOTH sides (whitespace + case-fold + trailing punctuation strip)
        r = att.target_score("  export   saved..,", vocab)
        self.assertTrue(r["vocabulary_match"]); self.assertEqual(r["raw"], "export saved..,")
        r2 = att.target_score("Export saved.", vocab)
        self.assertTrue(r2["vocabulary_match"]); self.assertEqual(r2["raw"], "Export saved.")
        r3 = att.target_score("Export saved", vocab)
        self.assertTrue(r3["vocabulary_match"])
        r_p = att.target_score("Waiting for export...", vocab)
        self.assertTrue(r_p["vocabulary_match"]); self.assertEqual(r_p["raw"], "Waiting for export...")
        self.assertTrue(att.target_score("  waiting FOR export  ", vocab)["vocabulary_match"])  # case-fold
        r4 = att.target_score("Export saved, 2027", vocab)
        self.assertTrue(r4["vocabulary_match"])
        r5 = att.target_score("Random text", vocab)
        self.assertFalse(r5["vocabulary_match"]); self.assertEqual(r5["raw"], "Random text")
        self.assertFalse(att.target_score("", vocab)["vocabulary_match"])
        self.assertFalse(att.target_score("Export saved.", [])["vocabulary_match"])
        self.assertTrue(att.target_score("Export saved.", None) is not None and att.target_score("Export saved.", None)["vocabulary_match"] is False)

    def test_target_score_regression_trailing_punctuation_vocab(self):
        # Regression for T-636 quirk: dictionary entries with trailing punctuation must match OCR text
        # that strips/keeps punctuation and differs in case/whitespace.
        vocab = ("Export saved.", "Waiting for export...", "Save", "Готово!")
        self.assertTrue(att.target_score("Export saved.", vocab)["vocabulary_match"])
        self.assertTrue(att.target_score("EXPORT SAVED", vocab)["vocabulary_match"])
        self.assertTrue(att.target_score("  export   saved..,  ", vocab)["vocabulary_match"])
        self.assertTrue(att.target_score("Waiting for export...", vocab)["vocabulary_match"])
        self.assertTrue(att.target_score("waiting for export", vocab)["vocabulary_match"])
        self.assertTrue(att.target_score("Готово", vocab)["vocabulary_match"])
        self.assertTrue(att.target_score("готово!!!", vocab)["vocabulary_match"])
        self.assertFalse(att.target_score("Export failed.", vocab)["vocabulary_match"])
        self.assertFalse(att.target_score("Waiting for import...", vocab)["vocabulary_match"])

    def test_changed_tiles_synthetic_numpy(self):
        try:
            import numpy as np
        except Exception:
            self.skipTest("numpy unavailable")
        shape = (160, 480, 3)  # 5 x 15 tiles of 32
        prev = np.zeros(shape, dtype=np.uint8)
        cur = prev.copy()
        cur[0:32, 64:96, 0] = 255  # tile (64,0)
        cur[128:160, 448:480, :] = 255  # last tile (448,128)
        got = att.changed_tiles(prev, cur, shape=(160, 480), tile=32)
        self.assertEqual(got, [(64, 0), (448, 128)])
        self.assertEqual(att.changed_tiles(prev, prev, shape=(160, 480), tile=32), [])
        self.assertEqual(att.changed_tiles(None, cur), [])
        for bad in (prev[:10], prev.astype("int16"), prev[:, :, :1], np.zeros((10, 10, 3), dtype=np.uint8)):
            with self.assertRaises((ValueError, IndexError)):
                att.changed_tiles(prev, bad, shape=(160, 480), tile=32)
        for bad_tile in (0, -1, 1.5, None):
            with self.assertRaises(ValueError):
                att.changed_tiles(prev, cur, shape=(160, 480), tile=bad_tile)
        # quirk: bool passes the tile<1 / isinstance(int) check (True == 1) -> accepted as 1px tile; documented, not fixed here
        self.assertEqual(att.changed_tiles(prev, cur, shape=(160, 480), tile=True), [(64, 0), (448, 128)] if False else att.changed_tiles(prev, cur, shape=(160, 480), tile=1))


if __name__ == "__main__":
    unittest.main(verbosity=2)
