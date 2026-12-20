"""T-656 pure-stdlib tests for tools/av_occlusion.py (occlusion check / rectangle intersection / policy).

Run: python -B -m unittest tests.test_av_occlusion -v
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import av_occlusion as o  # noqa: E402

T = [109, 138, 560, 220]     # target window rect (live values)
D = [339, 143, 300, 140]     # decoy overlapping the right part of the target


class RectTests(unittest.TestCase):
    def test_rect_intersects(self):
        self.assertTrue(o.rect_intersects(T, D))
        self.assertFalse(o.rect_intersects(T, [700, 138, 300, 140]))   # separated on x
        self.assertFalse(o.rect_intersects(T, [109, 400, 300, 140]))   # separated on y
        # touching edges only → no intersection
        self.assertFalse(o.rect_intersects([0, 0, 10, 10], [10, 0, 10, 10]))
        self.assertFalse(o.rect_intersects([0, 0, 100, 100], [20, 20, 0, 50]))  # degenerate
        self.assertFalse(o.rect_intersects([], [0, 0, 1, 1]))

    def test_intersection_area(self):
        self.assertEqual(o.intersection_area(T, D), 300 * 140)
        self.assertEqual(o.intersection_area(T, [700, 138, 300, 140]), 0)
        self.assertEqual(o.intersection_area([0, 0, 10, 10], [5, 5, 10, 10]), 25)

    def test_visible_fraction(self):
        self.assertEqual(o.visible_fraction(T, []), 1.0)
        v = o.visible_fraction(T, [D])
        self.assertLess(v, 1.0); self.assertGreater(v, 0.60)   # live measured ~0.651
        self.assertEqual(o.visible_fraction(T, [D, [700, 138, 300, 140]]), v)  # non-intersecting occluder no effect
        self.assertEqual(o.visible_fraction([0, 0, 0, 10], [D]), 0.0)
        # fully covered
        self.assertEqual(o.visible_fraction([0, 0, 50, 50], [[0, 0, 100, 100]]), 0.0)

    def test_target_rect_intersections(self):
        self.assertTrue(o.target_rect_intersections(T, [D]))
        self.assertFalse(o.target_rect_intersections(T, [[700, 138, 300, 140]]))
        self.assertFalse(o.target_rect_intersections(T, []))


class OwnershipTests(unittest.TestCase):
    def test_window_from_point_classify(self):
        self.assertEqual(o.window_from_point_classify(500, 500, 7, {500}), "target")
        self.assertEqual(o.window_from_point_classify(500, 500, 7), "target")
        self.assertEqual(o.window_from_point_classify(600, 500, 7, {500}), "other")
        self.assertEqual(o.window_from_point_classify(0, 500, 7, {500}), "none")

    def test_occlusion_policy(self):
        self.assertEqual(o.occlusion_policy(1.0)["use"], "dxgi_rect")
        p = o.occlusion_policy(0.651, clip_ok=True)
        self.assertEqual(p["use"], "printwindow_clip"); self.assertTrue(p["clip_for_state"]); self.assertIn("clipped", p["reason"])
        p2 = o.occlusion_policy(0.651, clip_ok=False)
        self.assertEqual(p2["use"], "dxgi_rect_with_occlusion_check"); self.assertFalse(p2["clip_for_state"])
        self.assertEqual(o.occlusion_policy(1.0, clip_ok=False)["use"], "dxgi_rect")

    def test_live_artifact_if_present(self):
        rep = ROOT / "lab/tasks/T-656-evidence/run/occlusion-report.json"
        if not rep.is_file():
            self.skipTest("live artifact not present")
        d = json.loads(rep.read_text(encoding="utf-8"))
        s = d["summary"]
        # DXGI region with overlap: decoy text visible in the target rect; PrintWindow: target-only
        self.assertTrue(s["decoy_present_in_dxgi_mid"])
        self.assertTrue(s["printwindow_decoy_absent"])
        self.assertTrue(s["printwindow_title_has_target"])
        self.assertEqual(d["policy_inputs"]["policy"]["use"], "printwindow_clip")
        self.assertLess(d["policy_inputs"]["visible_fraction"], 1.0)
        self.assertTrue(d["policy_inputs"]["intersects"])
        self.assertTrue(d["no_overlap"]["title_has_target"])
        self.assertEqual(d["point_classes"]["decoy_body"], "decoy"); self.assertEqual(d["point_classes"]["title"], "target")


if __name__ == "__main__":
    unittest.main()
