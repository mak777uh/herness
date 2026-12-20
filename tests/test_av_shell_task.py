"""T-635 tests for pure helpers of tools/av_shell_task.py (multi-element pilot on own Tk window).

Run: python -B -m unittest tests.test_av_shell_task -v
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import av_shell_task as t  # noqa: E402


def obs(rect, text):
    return {"rect": list(rect), "ocr_text": text}


class IdentityTests(unittest.TestCase):
    def test_text_similarity(self):
        self.assertEqual(t.text_similarity("abc", "abc"), 1.0)
        self.assertEqual(t.text_similarity("Abc  de", "abc de"), 1.0)
        self.assertEqual(t.text_similarity("", ""), 1.0)
        self.assertEqual(t.text_similarity("abc", ""), 0.0)
        sim = t.text_similarity("Export saved. Invoice 2026.", "Export saved. Invoice 2027.")
        self.assertGreater(sim, 0.8); self.assertLess(sim, 1.0)

    def test_iou_and_center(self):
        self.assertEqual(t.iou_rect([0, 0, 10, 10], [0, 0, 10, 10]), 1.0)
        self.assertEqual(t.iou_rect([0, 0, 10, 10], [20, 0, 10, 10]), 0.0)
        self.assertEqual(t.iou_rect([0, 0, 0, 10], [0, 0, 10, 10]), 0.0)
        self.assertEqual(t.center([0, 0, 10, 4]), (5.0, 2.0))

    def test_same_element_label_text_change_keeps_identity(self):
        old = {"rect_px": [0, 0, 560, 52], "text": "Export saved. Invoice 2026."}
        new = {"rect_px": [0, 0, 560, 54], "text": "Export saved. Invoice 2027."}
        self.assertTrue(t.same_element(old, new))

    def test_new_label_elsewhere_or_too_far_is_new(self):
        old = {"rect_px": [0, 0, 560, 52], "text": "Invoice export"}
        self.assertFalse(t.same_element(old, {"rect_px": [0, 100, 560, 52], "text": "Invoice export"}))
        self.assertFalse(t.same_element(old, {"rect_px": [0, 0, 560, 200], "text": "Invoice export"}))  # height ratio

    def test_weak_overlap_needs_text_similarity(self):
        old = {"rect_px": [0, 0, 100, 30], "text": "Auto-export"}
        # shift 12 px <= 0.6*30 = 18; IoU = 70/130 = 0.538 >= 0.5 -> geometry accepts even with different text
        self.assertTrue(t.same_element(old, {"rect_px": [12, 0, 100, 30], "text": "Clear"}))
        # a moved element beyond the shift limit is a different element
        self.assertFalse(t.same_element(old, {"rect_px": [40, 0, 100, 30], "text": "Auto-exports"}))
        # weak-overlap band: IoU in [0.3,0.5) with larger height allows text similarity to decide
        old2 = {"rect_px": [0, 0, 100, 60], "text": "Auto-export"}
        # [20,0,100,60]: IoU = 80/120 = 0.667 -> still >=0.5; use [50,0,100,60]: IoU=50/150=0.333, shift 50 <= 36? no (0.6*60=36)
        self.assertFalse(t.same_element(old2, {"rect_px": [50, 0, 100, 60], "text": "Auto-export"}))
        old3 = {"rect_px": [0, 0, 100, 100], "text": "Auto-export"}
        # [55,0,100,100]: IoU=45/155=0.29 <0.3 -> no; [50,0,100,100]: IoU=50/150=0.333, shift 50 <= 60 -> text decides
        self.assertTrue(t.same_element(old3, {"rect_px": [50, 0, 100, 100], "text": "Auto-exports"}))
        self.assertFalse(t.same_element(old3, {"rect_px": [50, 0, 100, 100], "text": "Clear"}))

    def test_update_state_initial_appeared(self):
        st, ev = t.update_state(None, [obs([0, 0, 560, 52], "Invoice export"), obs([0, 52, 560, 48], "Save Clear")], frame=0)
        self.assertEqual([e["type"] for e in ev], ["appeared", "appeared"])
        self.assertEqual(set(st["elements"]), {"el-1", "el-2"})

    def test_update_state_text_change_keeps_eid_changed(self):
        st, _ = t.update_state(None, [obs([0, 0, 560, 52], "Export saved. Invoice 2026."), obs([0, 52, 560, 48], "Save Clear")], frame=0)
        st2, ev = t.update_state(st, [obs([0, 0, 560, 55], "Export saved. Invoice 2027.")], frame=1, observed_rects=[[0, 0, 560, 55]])
        types = [e["type"] for e in ev]
        self.assertIn("changed", types)
        ch = next(e for e in ev if e["type"] == "changed")
        self.assertEqual(ch["eid"], "el-1"); self.assertIn("2027", ch["to"]); self.assertIn("2026", ch["from"])
        self.assertNotIn("gone", types)  # same element, not gone+new
        self.assertNotIn("appeared", types)
        self.assertEqual(st2["elements"]["el-1"]["text"], "Export saved. Invoice 2027.")
        self.assertIn("el-2", st2["elements"])  # untouched element outside observed ROI persists

    def test_update_state_new_text_new_eid(self):
        st, _ = t.update_state(None, [obs([0, 0, 560, 52], "Invoice export")], frame=0)
        st2, ev = t.update_state(st, [obs([300, 150, 200, 40], "Saved")], frame=1, observed_rects=[[0, 0, 560, 220]])
        ap = [e for e in ev if e["type"] == "appeared"]
        self.assertEqual(len(ap), 1); self.assertNotEqual(ap[0]["eid"], "el-1")
        self.assertTrue(any(e["type"] == "gone" and e["eid"] == "el-1" for e in ev))

    def test_update_state_moved(self):
        st, _ = t.update_state(None, [obs([0, 0, 560, 52], "Invoice export")], frame=0)
        st2, ev = t.update_state(st, [obs([0, 10, 560, 52], "Invoice export")], frame=1)
        mv = [e for e in ev if e["type"] == "moved"]
        self.assertEqual(len(mv), 1); self.assertEqual(mv[0]["eid"], "el-1")
        self.assertEqual(st2["elements"]["el-1"]["rect_px"], [0, 10, 560, 52])

    def test_update_state_gone_when_inside_observed_roi_and_persist_outside(self):
        st, _ = t.update_state(None, [obs([0, 0, 560, 52], "Invoice export"), obs([0, 100, 560, 44], "T Auto-export")], frame=0)
        st2, ev = t.update_state(st, [], frame=1, observed_rects=[[0, 0, 560, 55]])
        gone = [e for e in ev if e["type"] == "gone"]
        self.assertEqual([g["eid"] for g in gone], ["el-1"])  # el-2 centre outside the observed band -> persists
        self.assertIn("el-2", st2["elements"]); self.assertNotIn("el-1", st2["elements"])
        # empty OCR text is not an observation
        st3, ev3 = t.update_state(st, [obs([0, 0, 560, 55], "")], frame=2, observed_rects=[[0, 0, 560, 55]])
        self.assertEqual([g["eid"] for g in ev3 if g["type"] == "gone"], ["el-1"])

    def test_render_state_and_delta(self):
        st, _ = t.update_state(None, [obs([0, 0, 560, 52], "Invoice export")], frame=0)
        txt = t.render_state(st)
        self.assertIn("screen rev=1", txt); self.assertIn("[el-1]", txt); self.assertIn("Invoice export", txt)
        st2, _ = t.update_state(st, [obs([0, 0, 560, 55], "Export saved. Invoice 2026.")], frame=1)
        d = t.render_delta(st, st2)
        self.assertIn("~set el-1", d); self.assertIn("Invoice 2026.", d)
        self.assertEqual(t.render_delta(None, st), txt)


class PipesTests(unittest.TestCase):
    def test_rois_for_tiles_full_width_band(self):
        rois = t.rois_for_tiles([{"x": 0, "y": 1, "w": 64, "h": 40}], 16, 560, 220, margin=10)
        self.assertEqual(rois, [[0, 0, 560, 51]])
        rois2 = t.rois_for_tiles([{"x": 20, "y": 100, "w": 60, "h": 60}], 16, 560, 220, margin=5)
        self.assertEqual(rois2, [[15, 95, 70, 70]])

    def test_merge_neighbor_rois(self):
        self.assertEqual(t.merge_neighbor_rois([[0, 0, 10, 10], [13, 0, 5, 10]], 3), [[0, 0, 18, 10]])
        self.assertEqual(t.merge_neighbor_rois([[0, 0, 10, 10], [50, 50, 5, 5]], 2), [[0, 0, 10, 10], [50, 50, 5, 5]])

    def test_precondition_ok_and_refusals(self):
        win = {"hwnd": 5, "pid": 7, "x": 80, "y": 80, "w": 578, "h": 267, "visible": True, "alive": True, "title": "AV shell task"}
        exp = dict(win)
        self.assertTrue(t.check_preconditions(win, exp)[0])
        self.assertFalse(t.check_preconditions(dict(win, alive=False), exp)[0])
        self.assertFalse(t.check_preconditions(dict(win, visible=False), exp)[0])
        self.assertFalse(t.check_preconditions(dict(win, x=90), exp)[0])
        self.assertFalse(t.check_preconditions(dict(win, pid=8), exp)[0])
        self.assertFalse(t.check_preconditions(dict(win, hwnd=0), exp)[0])
        w = dict(win, sampled_ms=1000.0, max_age_ms=5000.0)
        self.assertFalse(t.check_preconditions(w, exp, now_ms=7000.0)[0])
        self.assertTrue(t.check_preconditions(w, exp, now_ms=2000.0)[0])

    def test_verdicts(self):
        v = t.choose_verdict("Invoice export", "Export saved. Invoice 2026.", "Export saved. Invoice 2026.")
        self.assertEqual(v["verdict"], "CONFIRMED"); self.assertTrue(v["confirmed"])
        v = t.choose_verdict("Invoice export", "Invoice export", "Export saved. Invoice 2026.")
        self.assertEqual(v["verdict"], "UNKNOWN"); self.assertFalse(v["confirmed"])
        v = t.choose_verdict("Invoice export", "Export saved. Invoice 2027.", "Export saved. Invoice 2026.")
        self.assertEqual(v["verdict"], "MISMATCH"); self.assertFalse(v["confirmed"])
        v = t.choose_verdict("a", "Export saved. Invoice 2026.", "Export saved. Invoice 2026.", refused=True)
        self.assertEqual(v["verdict"], "UNKNOWN")

    def test_time_to_first_change_and_ocr_matches(self):
        self.assertEqual(t.time_to_first_change([100.0, 150.0, 300.0], [False, True, True], 120.0), 30.0)
        self.assertIsNone(t.time_to_first_change([100.0], [False], 120.0))
        self.assertTrue(t.ocr_matches("Export saved.\r\nInvoice 2026.\r\nSave", "Export saved. Invoice 2026."))

    def test_live_run_artifact_if_present(self):
        rep = ROOT / "lab/tasks/T-635-evidence/run/task-report.json"
        if not rep.is_file():
            self.skipTest("live run artifact not present")
        d = json.loads(rep.read_text(encoding="utf-8"))
        self.assertEqual(d["verdict"]["verdict"], "CONFIRMED")
        self.assertEqual(d["tk_state"]["save"], 1)
        self.assertEqual(d["widget_after"]["label"], "Export saved. Invoice 2026.")
        self.assertEqual(d["widget_after"]["status"], "Saved")
        self.assertIn("changed", d["event_counts"])
        self.assertGreater(d["event_counts"]["changed"], 0)
        self.assertEqual(d["event_counts"]["gone"], 0)
        self.assertFalse(d["full_frames_saved"])
        self.assertEqual(len(d["initial"]["rois"]), 3)


if __name__ == "__main__":
    unittest.main()
