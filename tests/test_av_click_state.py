"""T-659 pure-stdlib tests for tools/av_click_state.py (state-verified checkbox click).

Run: python -B -m unittest tests.test_av_click_state -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import av_click_state as cs  # noqa: E402
from tools import av_checkbox_policy as cp  # noqa: E402


def _frame(w: int, h: int, ink_rects: list[tuple[int, int, int, int]], ink: int = 0) -> bytes:
    """Solid light frame with dark rectangles (window coords, x0,y0,x1,y1)."""
    px = bytearray([245, 245, 245] * (w * h))
    for x0, y0, x1, y1 in ink_rects:
        for y in range(y0, y1):
            for x in range(x0, x1):
                i = (y * w + x) * 3
                px[i:i + 3] = bytes((ink, ink, ink))
    return bytes(px)


class GeometryTests(unittest.TestCase):
    def test_caption_rect_widget_crop(self):
        r = cs.caption_rect()
        self.assertEqual(r, [18, 98, 116, 36])
        # covers the checkbutton widget (20,100,110,31) incl. indicator for tolerant stripping
        self.assertLessEqual(r[0], cs.CHECK_X)
        self.assertGreaterEqual(r[0] + r[2], cs.CHECK_X + cs.CHECK_W - 4)
        self.assertLessEqual(r[1], cs.CHECK_Y)
        self.assertGreaterEqual(r[1] + r[3], cs.CHECK_Y + cs.CHECK_H - 4)

    def test_indicator_box_inside_checkbutton(self):
        x0, y0, x1, y1 = cs.INDICATOR_BOX
        self.assertTrue(cs.CHECK_X <= x0 < x1 <= cs.CHECK_X + cs.CHECK_W)
        self.assertTrue(cs.CHECK_Y <= y0 < y1 <= cs.CHECK_Y + cs.CHECK_H)
        self.assertEqual((x1 - x0) * (y1 - y0), 49)  # measured diff bbox minus constant border row

    def test_click_local_is_widget_centre(self):
        self.assertEqual(cs.CLICK_LOCAL, (75, 115))
        self.assertTrue(cs.CHECK_X <= cs.CLICK_LOCAL[0] <= cs.CHECK_X + cs.CHECK_W)
        self.assertTrue(cs.CHECK_Y <= cs.CLICK_LOCAL[1] <= cs.CHECK_Y + cs.CHECK_H)


class InkStateTests(unittest.TestCase):
    W, H = 560, 220

    def test_off_frame_zero_ink(self):
        f = _frame(self.W, self.H, [])
        self.assertEqual(cs.state_from_frame(f, self.W), "OFF")

    def test_on_frame_check_ink(self):
        # measured ON signature: ~12-14 dark px inside indicator box (border row excluded)
        f = _frame(self.W, self.H, [(29, 115, 33, 119)])
        self.assertEqual(cs.state_from_frame(f, self.W), "ON")

    def test_border_row_alone_is_not_on(self):
        # the constant y113 border line is excluded from INDICATOR_BOX → cannot read as ON
        f = _frame(self.W, self.H, [(28, 113, 35, 114)])
        self.assertNotEqual(cs.state_from_frame(f, self.W), "ON")

    def test_partial_uniform_black_stays_unknown(self):
        # 3 uniform black px inside box → 1..7 dark, no mid-tones → UNKNOWN not ON
        f = _frame(self.W, self.H, [(29, 115, 32, 116)])
        self.assertEqual(cs.state_from_frame(f, self.W), "UNKNOWN")

    def test_ink_samples_shape_and_values(self):
        f = _frame(self.W, self.H, [(30, 115, 31, 116)])
        s = cs.ink_samples(f, self.W, cs.INDICATOR_BOX)
        self.assertEqual(len(s), 49)
        self.assertTrue(all(0 <= v <= 255 for v in s))
        self.assertEqual(sum(1 for v in s if v < 128), 1)


class CaptionMatchTests(unittest.TestCase):
    def test_exact_and_suffix(self):
        self.assertTrue(cs.caption_match("Auto-export"))
        self.assertTrue(cs.caption_match("T Auto-export"))
        self.assertTrue(cs.caption_match("IT  auto-export"))
        # OCR glyph noise on the indicator token is stripped tolerantly
        self.assertTrue(cs.caption_match("T™ Auto-export"))
        self.assertTrue(cs.caption_match("t- Auto-export"))
        # fixture-calibrated truncation: Tesseract drops final 1-2 chars on this small text
        self.assertTrue(cs.caption_match("T™ Auto-expo!"))
        self.assertTrue(cs.caption_match("Auto-expor"))
        # OCR punctuation noise normalizing to the exact label still matches
        self.assertTrue(cs.caption_match("‘Auto-export"))

    def test_truncation_rule_has_floor_and_is_prefix_only(self):
        self.assertFalse(cs.caption_match("Auto-ex"))        # <9 chars — too short to trust
        self.assertFalse(cs.caption_match("Auto-expon"))     # middle corruption, not a prefix
        self.assertFalse(cs.caption_match("Xuto-export"))    # not a prefix of expected
        self.assertFalse(cs.caption_match("Auto-export extra"))  # OCR longer than expected
        self.assertFalse(cs.caption_match("Save Auto-expo"))     # wrong leading word

    def test_rejects_corrupt(self):
        self.assertFalse(cs.caption_match("Auto export"))
        self.assertFalse(cs.caption_match(""))
        self.assertFalse(cs.caption_match("Save"))


class StateVerdictTests(unittest.TestCase):
    def test_flip_confirmed(self):
        v = cs.state_verdict("OFF", "ON", True, clicked=True, unchanged=False)
        self.assertEqual(v["verdict"], "CONFIRMED"); self.assertTrue(v["confirmed"])

    def test_on_to_off_confirmed(self):
        v = cs.state_verdict("ON", "OFF", True, clicked=True, unchanged=False)
        self.assertEqual(v["verdict"], "CONFIRMED")

    def test_no_flip_is_unknown(self):
        v = cs.state_verdict("OFF", "OFF", True, clicked=True, unchanged=False)
        self.assertEqual(v["verdict"], "UNKNOWN"); self.assertFalse(v["confirmed"])

    def test_unreadable_state_never_confirms(self):
        for b, a in (("UNKNOWN", "ON"), ("OFF", "UNKNOWN"), ("UNKNOWN", "UNKNOWN")):
            v = cs.state_verdict(b, a, True, clicked=True, unchanged=False)
            self.assertEqual(v["verdict"], "UNKNOWN")

    def test_caption_mismatch_blocks_confirm(self):
        v = cs.state_verdict("OFF", "ON", False, clicked=True, unchanged=False)
        self.assertEqual(v["verdict"], "MISMATCH")

    def test_no_click_refused(self):
        v = cs.state_verdict("OFF", "ON", True, clicked=False)
        self.assertEqual(v["verdict"], "UNKNOWN"); self.assertFalse(v["click_sent"])

    def test_expect_on_and_off(self):
        self.assertEqual(cs.state_verdict("OFF", "ON", True, clicked=True, expected_state="on")["verdict"], "CONFIRMED")
        self.assertEqual(cs.state_verdict("OFF", "ON", True, clicked=True, expected_state="off")["verdict"], "UNKNOWN")
        self.assertEqual(cs.state_verdict("ON", "OFF", True, clicked=True, expected_state="off")["verdict"], "CONFIRMED")

    def test_unchanged_no_change(self):
        v = cs.state_verdict("OFF", "OFF", True, clicked=True, unchanged=True)
        self.assertIn("no observed pixel change", v["reason"])


class SchemaTests(unittest.TestCase):
    def test_schema_and_reuse(self):
        self.assertEqual(cs.SCHEMA, "agentview.click-state.v1")
        self.assertEqual(cs.CAPTION_RECT, cs.caption_rect())
        # policy module is the T-658 calibrated one
        self.assertIn("true", cp.LEAD_TOKENS); self.assertIn("false", cp.LEAD_TOKENS)


if __name__ == "__main__":
    unittest.main()
