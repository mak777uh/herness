"""T-657 pure-stdlib tests for tools/av_click_text_v2.py (occlusion-aware click-by-text wiring).

Run: python -B -m unittest tests.test_av_click_text_v2 -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import av_click_text_v2 as v2  # noqa: E402
from tools import av_click_text as v1  # noqa: E402
from tools import av_occlusion as oc  # noqa: E402

T = [109, 138, 560, 220]     # target window rect (live values from T-654/656)
D = [239, 186, 130, 70]      # own decoy covering the Clear button area
TOP, CHILD, OTHER_TOP, PID = 5000, 5001, 9000, 4242


def _ga_root_map(mapping):
    def f(hwnd):
        return mapping.get(hwnd, hwnd)
    return f


class ChooseCaptureTests(unittest.TestCase):
    def test_no_occlusion_uses_dxgi(self):
        p = v2.choose_capture(1.0)
        self.assertFalse(p["clip_for_state"])
        self.assertEqual(p["state_reads"], "dxgi")
        self.assertNotIn("dxgi_fallback", p)

    def test_occluded_uses_printwindow_clip(self):
        p = v2.choose_capture(0.65)
        self.assertTrue(p["clip_for_state"])
        self.assertEqual(p["state_reads"], "printwindow_clip")
        self.assertEqual(p["verdict_reads"], "printwindow_clip")
        self.assertEqual(p["diff"], "dxgi")  # diff stays fast-path

    def test_occluded_without_clip_is_honest_fallback(self):
        p = v2.choose_capture(0.65, clip_ok=False)
        self.assertFalse(p["clip_for_state"])
        self.assertTrue(p.get("dxgi_fallback"))
        self.assertIn("may contain the occluder", p["reason"])

    def test_boundary_fraction(self):
        self.assertTrue(v2.choose_capture(0.9999)["clip_for_state"])   # any <1.0 with clip → clip
        self.assertFalse(v2.choose_capture(1.0)["clip_for_state"])


class AnchorOwnerTests(unittest.TestCase):
    """anchor_owner_class: window under the click point must root to the target top-level."""

    def test_same_hwnd_is_target(self):
        self.assertEqual(v2.anchor_owner_class(TOP, TOP, root_of=_ga_root_map({})), "target")

    def test_descendant_roots_to_target(self):
        # Tk child window: GetAncestor(GA_ROOT) returns the top-level
        roots = _ga_root_map({CHILD: TOP, 7000: CHILD})
        self.assertEqual(v2.anchor_owner_class(CHILD, TOP, root_of=roots), "target")
        self.assertEqual(v2.anchor_owner_class(7000, TOP, root_of=roots), "target")

    def test_foreign_window_is_other(self):
        # negative control: a realistic decoy hwnd whose root is its own top-level
        roots = _ga_root_map({OTHER_TOP: OTHER_TOP})
        self.assertEqual(v2.anchor_owner_class(OTHER_TOP, TOP, root_of=roots), "other")

    def test_none_when_no_window(self):
        self.assertEqual(v2.anchor_owner_class(0, TOP, root_of=_ga_root_map({})), "none")

    def test_root_of_exception_is_other_not_target(self):
        def boom(_h):
            raise OSError("hwnd gone")
        self.assertEqual(v2.anchor_owner_class(CHILD, TOP, root_of=boom), "other")

    def test_self_rooted_foreign_child(self):
        roots = _ga_root_map({1234: 1234})  # window roots to itself, != target
        self.assertEqual(v2.anchor_owner_class(1234, TOP, root_of=roots), "other")


class OccluderFilterTests(unittest.TestCase):
    WINS = [
        {"hwnd": TOP, "rect": T, "pid": PID, "cls": "TkTopLevel", "visible": True},
        {"hwnd": 6000, "rect": D, "pid": PID, "cls": "TkTopLevel", "visible": True},   # own decoy
        {"hwnd": 6001, "rect": [700, 138, 300, 140], "pid": 1, "cls": "CabinetWClass", "visible": True},  # foreign, no overlap
        {"hwnd": 6002, "rect": [200, 300, 200, 100], "pid": 1, "cls": "CabinetWClass", "visible": False},  # invisible
        {"hwnd": 6003, "rect": "bad", "pid": 1, "cls": "X", "visible": True},           # malformed
        {"hwnd": 6004, "rect": [109, 200, 560, 220], "pid": 1, "cls": "X", "visible": True},  # overlaps bottom
    ]

    def test_only_intersecting_visible_kept(self):
        out = v2.filter_occluders(self.WINS, T, {TOP}, own_pid=PID)
        hwnds = {o["hwnd"] for o in out}
        self.assertEqual(hwnds, {6000, 6004})
        # negative controls: separated window, invisible window, malformed rect all excluded
        self.assertNotIn(6001, hwnds); self.assertNotIn(6002, hwnds); self.assertNotIn(6003, hwnds)

    def test_target_itself_excluded(self):
        out = v2.filter_occluders(self.WINS, T, {TOP}, own_pid=PID)
        self.assertTrue(all(o["hwnd"] != TOP for o in out))

    def test_own_flag_marks_same_pid(self):
        out = {o["hwnd"]: o for o in v2.filter_occluders(self.WINS, T, {TOP}, own_pid=PID)}
        self.assertTrue(out[6000]["own"]); self.assertFalse(out[6004]["own"])

    def test_feeds_visible_fraction(self):
        out = v2.filter_occluders(self.WINS, T, {TOP}, own_pid=PID)
        vis = oc.visible_fraction(T, [o["rect"] for o in out])
        self.assertLess(vis, 1.0)
        # sanity: decoy alone covers the Clear button band region
        self.assertLess(oc.visible_fraction(T, [D]), 1.0)


class V1ReuseTests(unittest.TestCase):
    """The v2 loop reuses v1 pure helpers unchanged — verdict semantics must not drift."""

    TSV_WORDS = [
        {"text": "Save", "left": 22, "top": 12, "width": 40, "height": 14, "conf": 96},
        {"text": "Clear", "left": 102, "top": 12, "width": 44, "height": 14, "conf": 95},
    ]

    def test_token_bbox_anchor_inside(self):
        hit = v1.token_bbox(self.TSV_WORDS, "Save", origin=(v1.BTN_BAND[0], v1.BTN_BAND[1]))
        self.assertIsNotNone(hit)
        self.assertTrue(v1.anchor_in_window(hit["rect"], 560, 220))

    def test_verdict_refused_and_confirmed(self):
        v = v1.verdict_after("Invoice export", "", "Export saved. Invoice 2026.", refused=True, click_sent=False)
        self.assertEqual(v["verdict"], "UNKNOWN")
        self.assertFalse(v["confirmed"])
        v2c = v1.verdict_after("Invoice export", "Export saved. Invoice 2026. Saved", "Export saved. Invoice 2026.",
                               refused=False, click_sent=True)
        self.assertTrue(v2c["confirmed"])

    def test_schema_names(self):
        self.assertEqual(v2.SCHEMA, "agentview.click-text-occl.v1")
        self.assertEqual(v1.SCHEMA, "agentview.click-text.v1")


if __name__ == "__main__":
    unittest.main()
