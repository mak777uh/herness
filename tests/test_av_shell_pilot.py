"""T-627 tests for pure helpers of tools/av_shell_pilot.py (pilot on own Tk window: tile diff + ROI OCR + JSONL).

Run: python -B -m unittest tests.test_av_shell_pilot -v
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import av_shell_pilot as p  # noqa: E402


class HelperTests(unittest.TestCase):
    def test_pack_rgb24_from_rows_and_bytes(self):
        rows = [[[1, 2, 3], [4, 5, 6]], [[7, 8, 9], [10, 11, 12]]]
        raw = p.pack_rgb24(rows)
        self.assertEqual(len(raw), 2 * 2 * 3)
        self.assertEqual(raw[:3], bytes([1, 2, 3]))
        self.assertEqual(raw[-3:], bytes([10, 11, 12]))
        self.assertEqual(p.pack_rgb24(raw), raw)

    def test_tile_rects_and_expand(self):
        self.assertEqual(p.tile_rects([(14, 1), (14, 2)], 16, 520, 160), [[224, 16, 16, 16], [224, 32, 16, 16]])
        self.assertEqual(p.tile_rects([{"x": 0, "y": 0, "w": 64, "h": 41}], 16, 520, 160), [[0, 0, 64, 41]])
        self.assertEqual(p.tile_rects([(32, 9)], 16, 520, 160), [[512, 144, 8, 16]])  # clipped at frame edge
        self.assertEqual(p.expand_rect([5, 6, 10, 10], 3, 520, 160), [2, 3, 16, 16])
        self.assertEqual(p.expand_rect([0, 0, 5, 5], 3, 520, 160), [0, 0, 8, 8])

    def test_rois_from_tiles_with_margin(self):
        rois = p.rois_from_tiles([(14, 1)], 16, 520, 160, margin=6)
        self.assertEqual(rois, [[218, 10, 28, 28]])
        self.assertEqual(p.rois_from_tiles([], 16, 520, 160), [])

    def test_merge_neighbor_rois(self):
        self.assertEqual(p.merge_neighbor_rois([[0, 0, 10, 10]], 2), [[0, 0, 10, 10]])
        self.assertEqual(p.merge_neighbor_rois([[0, 0, 10, 10], [13, 0, 5, 10]], 3), [[0, 0,18, 10]])
        self.assertEqual(p.merge_neighbor_rois([[0, 0, 10, 10], [50, 50, 5, 5]], 2), [[0, 0, 10, 10], [50, 50, 5, 5]])
        self.assertEqual(p.merge_neighbor_rois([[0, 0, 10, 10], [10, 0, 10, 10], [20, 0, 10, 10]], 0), [[0, 0, 30, 10]])

    def test_text_line_roi_full_width_band(self):
        roi = p.text_line_roi([176, 16, 48, 33], 10, 520, 160)
        self.assertEqual(roi, [0, 6, 520, 53])
        tall = p.text_line_roi([10, 10, 40, 60], 10, 520, 160)
        self.assertEqual(tall, [0, 0, 60, 80])

    def test_crop_rgb24_and_validation(self):
        w, h = 4, 3
        rgb = bytes([x for y in range(h) for x in range(w) for _ in range(3)])
        c = p.crop_rgb24(rgb, w, h, [1, 1, 2, 1])
        self.assertEqual(c, bytes([1, 1, 1, 2, 2, 2]))
        with self.assertRaises(ValueError):
            p.crop_rgb24(rgb, w, h, [3, 0, 2, 1])
        with self.assertRaises(ValueError):
            p.crop_rgb24(rgb[:-1], w, h, [0, 0, 1, 1])

    def test_rgb24_to_rows_luma(self):
        rgb = bytes([0, 0, 0, 255, 255, 255])
        rows = p.rgb24_to_rows(rgb, 2, 1)
        self.assertEqual(rows, [[0, 255]])

    def test_measure_text_and_match(self):
        m = p.measure_text("Export saved. Invoice 2026.", "export saved. invoice 2026.")
        self.assertTrue(m["normalized_equal"]); self.assertEqual(m["cer"], 0.0); self.assertEqual(m["hit_rate"], 1.0)
        f = p.measure_text("Export saved. Invoice 2021.", "Export saved. Invoice 2020.")
        self.assertEqual(f["edit_distance"], 1)
        self.assertGreater(f["cer"], 0.0)
        self.assertTrue(p.ocr_matches_expected("Export saved.\r\nInvoice 2027.\r\nSave", "Export saved. Invoice 2027."))
        self.assertFalse(p.ocr_matches_expected("Export saved. Invoice 2026.", "Export saved. Invoice 2027."))

    def test_event_line_shape(self):
        ev = p.event_line(123.5, 7, [{"x": 0, "y": 0, "w": 64, "h": 41}], [{"rect": [0, 0, 520, 54], "ocr_text": "x", "ms": 5.5, "extra": 1}])
        self.assertEqual(ev, {"ts": 123.5, "frame": 7, "changed_tiles": [{"x": 0, "y": 0, "w": 64, "h": 41}], "rois": [{"rect": [0, 0, 520, 54], "ocr_text": "x", "ms": 5.5}]})
        json.dumps(ev)

    def test_merge_observation_state_keeps_ids_on_overlap(self):
        rois = [{"rect": [0, 0, 520, 54], "ocr_text": "Export saved. Invoice 2026.", "ms": 10}]
        s1 = p.merge_observation_state(None, 0, rois, screen_w=520, screen_h=160)
        self.assertEqual(s1["rev"], 1)
        e = s1["elements"]["roi-0"]
        self.assertEqual(e["text"], "Export saved. Invoice 2026."); self.assertEqual(e["source"], "ocr_simulated"); self.assertEqual(e["conf"], 1.0)
        rois2 = [{"rect": [0, 0, 520, 54], "ocr_text": "Export saved. Invoice 2027.", "ms": 12}]
        s2 = p.merge_observation_state(s1, 1, rois2, screen_w=520, screen_h=160)
        self.assertEqual(s2["rev"], 2)
        self.assertEqual(len(s2["elements"]), 1)
        self.assertEqual(s2["elements"]["roi-0"]["text"], "Export saved. Invoice 2027.")
        # empty OCR -> "?" and conf 0
        s3 = p.merge_observation_state(None, 0, [{"rect": [0, 0, 10, 10], "ocr_text": "", "ms": 1}], screen_w=520, screen_h=160)
        self.assertEqual(s3["elements"]["roi-0"]["text"], "?"); self.assertEqual(s3["elements"]["roi-0"]["conf"], 0.0)
        # control characters sanitised
        s4 = p.merge_observation_state(None, 0, [{"rect": [0, 0, 10, 10], "ocr_text": "a\r\nb", "ms": 1}], screen_w=520, screen_h=160)
        self.assertNotIn("\n", s4["elements"]["roi-0"]["text"]); self.assertNotIn("\r", s4["elements"]["roi-0"]["text"])

    def test_render_state_and_delta_use_terminal_projector(self):
        s1 = p.merge_observation_state(None, 0, [{"rect": [0, 0, 520, 54], "ocr_text": "Export saved. Invoice 2026.", "ms": 10}], screen_w=520, screen_h=160)
        txt = p.render_state(s1)
        self.assertIn("screen rev=1", txt); self.assertIn("[roi-0]", txt); self.assertIn("Export saved. Invoice 2026.", txt)
        s2 = p.merge_observation_state(s1, 1, [{"rect": [0, 0, 520, 54], "ocr_text": "Export saved. Invoice 2027.", "ms": 12}], screen_w=520, screen_h=160)
        delta = p.render_state_delta(s1, s2)
        self.assertIn("~set roi-0", delta)
        self.assertIn("Export saved. Invoice 2027.", delta)
        self.assertEqual(p.render_state_delta(None, s1), txt)

    def test_summary_metrics(self):
        events = [
            {"frame": 0, "changed_tiles": [], "rois": [], "capture_ms": 5.0, "event_ms": None},
            {"frame": 1, "changed_tiles": [{"x": 0, "y": 0, "w": 64, "h": 41}], "rois": [{"rect": [0, 0, 520, 54], "ocr_text": "Export saved. Invoice 2026.", "ms": 100.0}], "capture_ms": 3.0, "event_ms": 120.0},
            {"frame": 2, "changed_tiles": [{"x": 0, "y": 0, "w": 64, "h": 41}], "rois": [{"rect": [0, 0, 520, 54], "ocr_text": "Export saved. Invoice 2027.", "ms": 200.0}], "capture_ms": 4.0, "event_ms": 250.0},
        ]
        m = p.summary_metrics(events, "Export saved. Invoice 2026.", "Export saved. Invoice 2027.")
        self.assertEqual(m["frames"], 3); self.assertEqual(m["changed_frames"], [1, 2])
        self.assertEqual(m["old_text_roi_hits"], 1); self.assertEqual(m["new_text_roi_hits"], 1); self.assertTrue(m["new_text_seen"])
        self.assertEqual(m["ocr_ms_mean"], 150.0); self.assertAlmostEqual(m["capture_ms_mean"], 4.0); self.assertEqual(m["event_ms_max"], 250.0)

    def test_repo_run_artifacts_shape_if_present(self):
        rep = ROOT / "lab/tasks/T-627-evidence/run3/pilot-report.json"
        if not rep.is_file():
            self.skipTest("pilot run artifacts not present")
        d = json.loads(rep.read_text(encoding="utf-8"))
        self.assertEqual(d["backend"], "dxgi-dxcam")
        self.assertTrue(d["summary"]["new_text_seen"])
        self.assertFalse(d["full_frames_saved"])
        ev = [json.loads(l) for l in (rep.parent / "events.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertTrue(all("changed_tiles" in e and "rois" in e for e in ev))


if __name__ == "__main__":
    unittest.main()
