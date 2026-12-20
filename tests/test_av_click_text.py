"""T-654 pure-stdlib tests for tools/av_click_text.py (CLICK-BY-OCR-TEXT: matching, token→bbox mapping,
refusal, verdict, TSV parsing).

Run: python -B -m unittest tests.test_av_click_text -v
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import av_click_text as c  # noqa: E402

WORDS = [
    {"text": "Save", "left": 34, "top": 20, "width": 36, "height": 13, "conf": 96.9},
    {"text": "Clear", "left": 112, "top": 19, "width": 39, "height": 14, "conf": 95.6},
]
ORIGIN = (0, 46)  # buttons band origin (BTN_BAND [0,46,560,44])


class TokenTests(unittest.TestCase):
    def test_find_token_exact_case_insensitive(self):
        a = c.find_token(WORDS, "Save")
        self.assertEqual(len(a), 1); self.assertEqual(a[0]["text"], "Save"); self.assertEqual(a[0]["width"], 36)
        self.assertEqual(len(c.find_token(WORDS, "save")), 1)
        self.assertEqual(len(c.find_token(WORDS, "CLEAR")), 1)

    def test_find_token_absent_or_garbled(self):
        self.assertEqual(c.find_token(WORDS, "Delete"), [])
        self.assertEqual(c.find_token(WORDS, "Sove"), [])
        self.assertEqual(c.find_token(WORDS, ""), [])
        self.assertEqual(c.find_token([], "Save"), [])
        # partial word must not match
        self.assertEqual(c.find_token(WORDS, "Sav"), [])

    def test_multiword_run_same_line(self):
        w = [{"text": "Auto-export", "left": 10, "top": 5, "width": 80, "height": 12, "conf": 90},
             {"text": "Data", "left": 10, "top": 30, "width": 30, "height": 12, "conf": 90},
             {"text": "Secrets", "left": 44, "top": 31, "width": 40, "height": 12, "conf": 90}]
        r = c.find_token(w, "data secrets")
        self.assertEqual(len(r), 1); self.assertEqual(r[0]["words"], 2)
        self.assertEqual((r[0]["left"], r[0]["top"], r[0]["width"], r[0]["height"]), (10, 30, 74, 13))
        # words on different lines don't form a run
        self.assertEqual(c.find_token(w, "Auto-export Data"), [])

    def test_map_bbox_and_anchor(self):
        b = c.map_bbox(WORDS[0], ORIGIN)
        self.assertEqual(b, [34, 66, 36, 13])
        hit = c.token_bbox(WORDS, "Save", origin=ORIGIN)
        self.assertEqual(hit["rect"], [34, 66, 36, 13]); self.assertEqual(hit["anchor"], [52, 72])
        hit2 = c.token_bbox(WORDS, "Clear", origin=ORIGIN)
        self.assertEqual(hit2["anchor"], [131, 72])

    def test_anchor_in_window(self):
        self.assertTrue(c.anchor_in_window([34, 66, 36, 13], 560, 220))
        self.assertFalse(c.anchor_in_window([-1, 66, 36, 13], 560, 220))
        self.assertFalse(c.anchor_in_window([540, 66, 36, 13], 560, 220))
        self.assertFalse(c.anchor_in_window([34, 66, 0, 13], 560, 220))

    def test_pick_action_found_absent_case(self):
        boxes = {"save": c.token_bbox(WORDS, "Save", ORIGIN), "clear": c.token_bbox(WORDS, "Clear", ORIGIN)}
        a = c.pick_action("Save", boxes); self.assertFalse(a["refuse"]); self.assertEqual(a["anchor"], [52, 72]); self.assertEqual(a["rect"], [34, 66, 36, 13])
        a2 = c.pick_action("CLEAR", {"clear": c.token_bbox(WORDS, "Clear", ORIGIN)}); self.assertFalse(a2["refuse"]); self.assertEqual(a2["anchor"], [131, 72])
        r = c.pick_action("Delete", boxes); self.assertTrue(r["refuse"]); self.assertIsNone(r["anchor"]); self.assertIn("not found", r["reason"])

    def test_refuse_reason(self):
        self.assertIsNone(c.refuse_reason("Save", True, True, True))
        self.assertIn("not found", c.refuse_reason("Delete", False, True, True))
        self.assertIn("outside", c.refuse_reason("Save", True, False, True))
        self.assertIn("precondition", c.refuse_reason("Save", True, True, False))

    def test_parse_tsv_words(self):
        tsv = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n" \
              "1\t1\t0\t0\t0\t0\t0\t0\t560\t44\t-1\t\n5\t1\t1\t1\t1\t1\t34\t20\t36\t13\t96.9\tSave\n" \
              "5\t1\t1\t1\t1\t2\t112\t19\t39\t14\t95.6\tClear\n"
        w = c.parse_tsv_words(tsv)
        self.assertEqual([x["text"] for x in w], ["Save", "Clear"])
        self.assertEqual(w[0]["left"], 34); self.assertEqual(w[1]["height"], 14)
        self.assertEqual(c.parse_tsv_words("garbage\n"), [])
        self.assertEqual(c.parse_tsv_words(""), [])

    def test_retained_live_artifacts_if_present(self):
        base = ROOT / "lab/tasks/T-654-evidence"
        for name in ("run_save", "run_save2", "run_save3"):
            rep = base / name / "report.json"
            if not rep.is_file():
                self.skipTest("live artifacts not present")
            d = __import__("json").loads(rep.read_text(encoding="utf-8"))
            self.assertEqual(d["verdict"]["verdict"], "CONFIRMED", name)
            self.assertEqual(d["click_target"]["window_xy"], [52, 72], name)  # centroid of OCR bbox [34,66,36,13]
            self.assertEqual(d["tk_state"]["save"], 1, name); self.assertEqual(d["tk_state"]["clear"], 0, name)
            self.assertTrue(any("Export saved. Invoice 2026." in x["ocr_text"] for fr in d["after_rois"] for x in fr["rois"]), name)
        rc = base / "run_clear" / "report.json"
        if rc.is_file():
            d = __import__("json").loads(rc.read_text(encoding="utf-8"))
            self.assertEqual(d["verdict"]["verdict"], "CONFIRMED"); self.assertEqual(d["click_target"]["window_xy"], [131, 72])
            self.assertEqual(d["tk_state"]["clear"], 1); self.assertEqual(d["tk_state"]["save"], 0)
        rd = base / "run_delete" / "report.json"
        if rd.is_file():
            d = __import__("json").loads(rd.read_text(encoding="utf-8"))
            self.assertEqual(d["verdict"]["verdict"], "UNKNOWN"); self.assertFalse(d["verdict"]["confirmed"])
            self.assertIsNone(d.get("ocr_hit")); self.assertNotIn("action", d); self.assertIn("not found", d["verdict"]["reason"])


class VerdictTests(unittest.TestCase):
    def test_confirmed_requires_expected_text_and_click(self):
        v = c.verdict_after("Invoice export", "Export saved. Invoice 2026.", "Export saved. Invoice 2026.", click_sent=True)
        self.assertEqual(v["verdict"], "CONFIRMED"); self.assertTrue(v["confirmed"])
        v2 = c.verdict_after("Invoice export", "Export saved. Invoice 2026.", "Export saved. Invoice 2026.", click_sent=False)
        self.assertEqual(v2["verdict"], "UNKNOWN"); self.assertFalse(v2["confirmed"])
        v3 = c.verdict_after("Invoice export", "Export saved. Invoice 2026.", "Export saved. Invoice 2026.", refused=True, click_sent=True)
        self.assertFalse(v3["confirmed"]); self.assertEqual(v3["verdict"], "UNKNOWN")

    def test_refuted_unchanged_and_mismatch(self):
        v = c.verdict_after("Invoice export", "Invoice export", "Export saved. Invoice 2026.", click_sent=True)
        self.assertEqual(v["verdict"], "UNKNOWN"); self.assertIn("refuted", v["reason"])
        v2 = c.verdict_after("Invoice export", "Export saved. Invoice 2027.", "Export saved. Invoice 2026.", click_sent=True)
        self.assertEqual(v2["verdict"], "MISMATCH"); self.assertFalse(v2["confirmed"])
        v3 = c.verdict_after("Invoice export", "", "Export saved. Invoice 2026.", click_sent=True)
        self.assertEqual(v3["verdict"], "MISMATCH"); self.assertFalse(v3["confirmed"])


if __name__ == "__main__":
    unittest.main()
