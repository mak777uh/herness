"""T-664 pure tests for tools/av_shell_sequence_state.py — no Tk/dxcam/PIL needed."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

import tools.av_shell_sequence_state as sq  # noqa: E402


def _step_verdict(v):
    return {"verdict": v, "confirmed": v == "CONFIRMED"}


def _receipt(name, v):
    return {"step": name, "verdict": _step_verdict(v)}


class TestTitleMatch(unittest.TestCase):
    def test_exact(self):
        self.assertTrue(sq.title_match("Export saved. Invoice 2026.", "Export saved. Invoice 2026."))

    def test_case_punct_insensitive(self):
        self.assertTrue(sq.title_match("export saved invoice 2026", "Export saved. Invoice 2026."))

    def test_containment_rejected(self):
        # strict equality only: extra/missing chars must not confirm
        self.assertFalse(sq.title_match("xx Export saved. Invoice 2026. yy", "Export saved. Invoice 2026."))

    def test_wrong_title_rejected(self):
        self.assertFalse(sq.title_match("Invoice export", "Export saved. Invoice 2026."))

    def test_empty_rejected(self):
        self.assertFalse(sq.title_match("", "Invoice export"))
        self.assertFalse(sq.title_match("Invoice export", ""))

    def test_single_char_difference_rejected(self):
        # regression: 2026 vs 2027 must NOT match — observed live false-positive with fuzzy match
        self.assertFalse(sq.title_match("Export saved. Invoice 2026.", "Export saved. Invoice 2027."))

    def test_ocr_char_drop_now_unknown_not_confirmed(self):
        # strict contract: a dropped char yields no match -> honest UNKNOWN upstream, never CONFIRMED
        self.assertFalse(sq.title_match("Export saved. Invoice 202", "Export saved. Invoice 2026."))


class TestSequenceVerdict(unittest.TestCase):
    def _all(self, v):
        return [_receipt(s["name"], v) for s in sq.SEQUENCE]

    def test_all_confirmed(self):
        v = sq.sequence_verdict(self._all("CONFIRMED"))
        self.assertEqual(v["verdict"], "CONFIRMED")
        self.assertTrue(v["confirmed"])

    def test_one_unknown_makes_unknown(self):
        rs = self._all("CONFIRMED"); rs[2] = _receipt("save_2026", "UNKNOWN")
        v = sq.sequence_verdict(rs)
        self.assertEqual(v["verdict"], "UNKNOWN")
        self.assertFalse(v["confirmed"])

    def test_refused_is_unknown(self):
        rs = self._all("CONFIRMED"); rs[0] = _receipt("check_on", "UNKNOWN")
        self.assertEqual(sq.sequence_verdict(rs)["verdict"], "UNKNOWN")

    def test_mismatch_without_unknown(self):
        rs = self._all("CONFIRMED"); rs[3] = _receipt("save_2027", "MISMATCH")
        self.assertEqual(sq.sequence_verdict(rs)["verdict"], "MISMATCH")

    def test_empty_plan_unknown(self):
        self.assertEqual(sq.sequence_verdict([])["verdict"], "UNKNOWN")


class TestPlan(unittest.TestCase):
    def test_five_steps_order(self):
        self.assertEqual([s["name"] for s in sq.SEQUENCE],
                         ["check_on", "check_off", "save_2026", "save_2027", "clear"])

    def test_checkbox_steps_use_calibrated_point(self):
        self.assertEqual(sq.SEQUENCE[0]["point"], list(__import__("tools.av_click_state", fromlist=["x"]).CLICK_LOCAL))
        self.assertEqual(sq.SEQUENCE[0]["expect_state"], "on")
        self.assertEqual(sq.SEQUENCE[1]["expect_state"], "off")

    def test_title_steps_have_expected_titles(self):
        import tools.av_shell_task as st
        self.assertEqual(sq.SEQUENCE[2]["expect_title"], st.T2)
        self.assertEqual(sq.SEQUENCE[3]["expect_title"], st.T3)
        self.assertEqual(sq.SEQUENCE[4]["expect_title"], st.T1)

    def test_receipt_schema_keys(self):
        r = sq.step_receipt(sq.SEQUENCE[0], 1, _step_verdict("CONFIRMED"), {"before": {}}, {"dispatch_ms": 1})
        for k in ("step", "kind", "attempt", "point_window", "expect_state", "expect_title",
                  "reads", "timings_ms", "verdict"):
            self.assertIn(k, r)


if __name__ == "__main__":
    unittest.main()
