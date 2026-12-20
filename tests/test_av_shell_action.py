"""T-631 tests for pure helpers of tools/av_shell_action.py (closed-loop action pilot on own Tk window).

Run: python -B -m unittest tests.test_av_shell_action -v
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import av_shell_action as a  # noqa: E402

WIN = {"hwnd": 123, "pid": 1000, "x": 100, "y": 100, "w": 538, "h": 207, "visible": True, "alive": True, "title": "AV shell action"}
EXP = {"hwnd": 123, "pid": 1000, "title": "AV shell action", "x": 100, "y": 100, "w": 538, "h": 207}


class PreconditionTests(unittest.TestCase):
    def test_ok_when_window_alive_visible_same_pid_and_rect(self):
        ok, reasons = a.check_preconditions(WIN, expected=EXP)
        self.assertTrue(ok); self.assertEqual(reasons, [])

    def test_refuse_when_not_alive_or_not_visible(self):
        w = dict(WIN, alive=False)
        ok, reasons = a.check_preconditions(w, expected=EXP)
        self.assertFalse(ok); self.assertIn("window not alive", reasons)
        w = dict(WIN, visible=False)
        ok, reasons = a.check_preconditions(w, expected=EXP)
        self.assertFalse(ok); self.assertIn("window not visible", reasons)

    def test_refuse_when_moved_or_pid_changed_or_no_hwnd(self):
        ok, reasons = a.check_preconditions(dict(WIN, x=140), expected=EXP)
        self.assertFalse(ok); self.assertTrue(any("x changed" in r for r in reasons))
        ok, reasons = a.check_preconditions(dict(WIN, y=101), expected=EXP)
        self.assertFalse(ok)
        ok, reasons = a.check_preconditions(dict(WIN, hwnd=0), expected=EXP)
        self.assertFalse(ok); self.assertIn("no hwnd", reasons)
        ok, reasons = a.check_preconditions(dict(WIN, pid=2000), expected={"pid": 1000})
        self.assertFalse(ok); self.assertTrue(any("pid changed" in r for r in reasons))

    def test_refuse_when_missing_or_stale(self):
        ok, reasons = a.check_preconditions(None, expected=EXP)
        self.assertFalse(ok); self.assertEqual(reasons, ["no window observation"])
        w = dict(WIN, sampled_ms=1000.0, max_age_ms=5000.0)
        self.assertFalse(a.check_preconditions(w, expected=EXP, now_ms=7000.0)[0])
        self.assertTrue(a.check_preconditions(w, expected=EXP, now_ms=3000.0)[0])

    def test_refuse_when_title_changed(self):
        ok, reasons = a.check_preconditions(dict(WIN, title="x"), expected=EXP)
        self.assertFalse(ok); self.assertIn("title changed", reasons)


class VerdictTests(unittest.TestCase):
    def test_confirmed_when_after_contains_expected_new_text(self):
        v = a.choose_verdict("Export saved. Invoice 2026.", "Export saved. Invoice 2027.", "Export saved. Invoice 2027.")
        self.assertEqual(v["verdict"], "CONFIRMED"); self.assertTrue(v["confirmed"])

    def test_unknown_refuted_when_unchanged(self):
        v = a.choose_verdict("Export saved. Invoice 2026.", "Export saved. Invoice 2026.", "Export saved. Invoice 2027.")
        self.assertEqual(v["verdict"], "UNKNOWN"); self.assertFalse(v["confirmed"]); self.assertIn("refuted", v["reason"])
        v2 = a.choose_verdict("x", "y", "z", unchanged=True)
        self.assertEqual(v2["verdict"], "UNKNOWN"); self.assertFalse(v2["confirmed"])

    def test_mismatch_when_changed_but_not_expected(self):
        v = a.choose_verdict("Export saved. Invoice 2026.", "Export saved. Invoice 2028.", "Export saved. Invoice 2027.")
        self.assertEqual(v["verdict"], "MISMATCH"); self.assertFalse(v["confirmed"])

    def test_refused_when_precondition_failed(self):
        v = a.choose_verdict("Export saved. Invoice 2026.", "Export saved. Invoice 2027.", "Export saved. Invoice 2027.", refused=True)
        self.assertEqual(v["verdict"], "UNKNOWN"); self.assertFalse(v["confirmed"]); self.assertIn("refused", v["reason"])

    def test_ocr_matches_whitespace_and_case(self):
        self.assertTrue(a.ocr_matches("Export saved.\r\nInvoice 2027.\r\nSave", "Export saved. Invoice 2027."))
        self.assertTrue(a.ocr_matches("save", "Save"))
        self.assertFalse(a.ocr_matches("Export saved. Invoice 2026.", "Invoice 2027"))


class HelperTests(unittest.TestCase):
    def test_time_to_first_change(self):
        self.assertEqual(a.time_to_first_change([100.0, 150.0, 250.0], [False, True, True], 120.0), 30.0)
        self.assertIsNone(a.time_to_first_change([100.0, 150.0], [False, False], 120.0))
        self.assertIsNone(a.time_to_first_change([], [], 0.0))

    def test_event_line_shape(self):
        ev = a.event_line(5.0, 2, [{"x": 0, "y": 1, "w": 64, "h": 40}], [{"rect": [0, 0, 520, 51], "ocr_text": "x", "ms": 12.3, "extra": 1}], phase="after", action="click")
        self.assertEqual(ev, {"ts": 5.0, "frame": 2, "changed_tiles": [{"x": 0, "y": 1, "w": 64, "h": 40}], "rois": [{"rect": [0, 0, 520, 51], "ocr_text": "x", "ms": 12.3}], "phase": "after", "action": "click"})
        json.dumps(ev)

    def test_merge_state_keeps_id_and_sanitises(self):
        s1 = a.merge_state(None, 0, [{"rect": [0, 0, 520, 56], "ocr_text": "Export saved. Invoice 2026."}])
        self.assertEqual(s1["rev"], 1); e = s1["elements"]["roi-0"]
        self.assertEqual(e["text"], "Export saved. Invoice 2026."); self.assertEqual(e["source"], "ocr_simulated"); self.assertEqual(e["conf"], 1.0)
        s2 = a.merge_state(s1, 1, [{"rect": [0, 0, 520, 51], "ocr_text": "Export saved.\r\nInvoice 2027."}])
        self.assertEqual(list(s2["elements"]), ["roi-0"]); self.assertEqual(s2["elements"]["roi-0"]["text"], "Export saved. Invoice 2027.")
        s3 = a.merge_state(None, 0, [{"rect": [0, 0, 10, 10], "ocr_text": ""}])
        self.assertEqual(s3["elements"]["roi-0"]["text"], "?"); self.assertEqual(s3["elements"]["roi-0"]["conf"], 0.0)

    def test_render_state_and_delta(self):
        s1 = a.merge_state(None, 0, [{"rect": [0, 0, 520, 56], "ocr_text": "Export saved. Invoice 2026."}])
        t = a.render_state(s1)
        self.assertIn("screen rev=1", t); self.assertIn("[roi-0]", t); self.assertIn("Export saved. Invoice 2026.", t)
        s2 = a.merge_state(s1, 1, [{"rect": [0, 0, 520, 51], "ocr_text": "Export saved. Invoice 2027."}])
        d = a.render_delta(s1, s2)
        self.assertIn("~set roi-0", d); self.assertIn("Invoice 2027.", d)
        self.assertEqual(a.render_delta(None, s1), t)

    def test_diff_frames_detects_change(self):
        w, h = 8, 4
        base = bytes([240] * (w * h * 3))
        cur = bytearray(base); cur[(2 * w + 3) * 3] = 10
        ch = a.diff_frames(base, bytes(cur), w, h, tile=4)
        self.assertTrue(ch); self.assertIn((0, 0), ch)
        self.assertEqual(a.diff_frames(base, base, w, h, tile=4), [])

    def test_live_run_artifact_if_present(self):
        rep = ROOT / "lab/tasks/T-631-evidence/run/action-report.json"
        if not rep.is_file():
            self.skipTest("live action artifact not present")
        d = json.loads(rep.read_text(encoding="utf-8"))
        self.assertEqual(d["verdict"]["verdict"], "CONFIRMED")
        self.assertTrue(d["verdict"]["confirmed"])
        self.assertTrue(d["new_label_seen"])
        self.assertEqual(d["after_texts"], ["Export saved. Invoice 2027."])
        self.assertEqual(d["label_text_after"], "Export saved. Invoice 2027.")
        self.assertEqual(d["status_text_after"], "Saved")
        self.assertTrue(d["precondition_before_action"]["ok"])
        self.assertFalse(d["full_frames_saved"])
        self.assertIn("Export saved. Invoice 2027.", d["terminal_screen"])


if __name__ == "__main__":
    unittest.main()
