"""T-652 pure-stdlib helper tests for tools/av_ocr_topo.py (OCR config topology on small own labels).

Run: python -B -m unittest tests.test_av_ocr_topo -v
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import av_ocr_topo as t  # noqa: E402


class TextMetricTests(unittest.TestCase):
    def test_norm(self):
        self.assertEqual(t.norm("  Save\r\n "), "save")
        self.assertEqual(t.norm("T Auto-export"), "t auto-export")
        self.assertEqual(t.norm(None), "")

    def test_levenshtein(self):
        self.assertEqual(t.levenshtein("kitten", "sitting"), 3)
        self.assertEqual(t.levenshtein("Save", "Save"), 0)
        self.assertEqual(t.levenshtein("", "abc"), 3)
        self.assertEqual(t.levenshtein("abc", "ab"), 1)

    def test_cer(self):
        self.assertEqual(t.cer("Clear", "clear"), 0.0)
        self.assertEqual(t.cer("Clear", "Clear."), round(1 / 5, 4))
        self.assertEqual(t.cer("Auto-export", "T Auto-export"), round(2 / 11, 4))
        self.assertEqual(t.cer("Save", ""), 1.0)
        self.assertEqual(t.cer("", ""), 0.0)
        self.assertEqual(t.cer("", "x"), 1.0)

    def test_exact(self):
        self.assertTrue(t.exact("Save", " save "))
        self.assertFalse(t.exact("Auto-export", "T Auto-export"))
        self.assertFalse(t.exact("Save", "Save."))
        self.assertFalse(t.exact("", ""))

    def test_vote_majority_tie_and_empty(self):
        self.assertEqual(t.vote(["Save", "save", "Save."]), ("save", 2, 3))
        # tie: longest winner
        self.assertEqual(t.vote(["ab", "abcd", "ab", "abcd"]), ("abcd", 2, 4))
        self.assertEqual(t.vote([]), ("", 0, 0))
        self.assertEqual(t.vote(["", "", ""]), ("", 3, 3))
        win, v, n = t.vote(["T Auto-export"] * 11 + ["IT Auto-export"] * 3 + ["F Auto-export"] * 3)
        self.assertEqual((win, v, n), ("t auto-export", 11, 17))

    def test_first_exact(self):
        ranked = [("baseline", "T Auto-export"), ("psm7", "Auto-export"), ("psm11", "Auto-Export")]
        self.assertEqual(t.first_exact("Auto-export", ranked), "Auto-export")
        self.assertEqual(t.first_exact("Save", ranked), "T Auto-export")  # no exact → highest-ranked non-empty
        self.assertEqual(t.first_exact("Save", [("a", ""), ("b", " ")]), "")
        self.assertEqual(t.first_exact("Save", []), "")


class TsvTests(unittest.TestCase):
    def test_parse_tsv(self):
        tsv = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n5\t1\t1\t1\t1\t1\t9\t10\t20\t12\t93.5\tSave\n5\t1\t1\t1\t1\t2\t31\t10\t20\t12\t-1\t \n"
        p = t.parse_tsv(tsv)
        self.assertEqual(p["text"], "Save")
        self.assertEqual(p["mean_conf"], 93.5)
        self.assertEqual(p["lines"], 2)

    def test_parse_tsv_empty_and_garbled(self):
        self.assertEqual(t.parse_tsv(""), {"text": "", "mean_conf": None, "lines": 0})
        self.assertEqual(t.parse_tsv("garbage\nnot\ta\ttsv")["text"], "")


class SummaryTests(unittest.TestCase):
    def test_summarize_config_filters_by_region(self):
        rows = [{"region": "save", "config": "baseline", "text": "Save", "ok": True, "cer": 0.0, "ms": 10.0},
                {"region": "save", "config": "baseline", "text": "Save", "ok": True, "cer": 0.0, "ms": 20.0},
                {"region": "save", "config": "baseline", "text": "Sove", "ok": False, "cer": 0.25, "ms": 30.0},
                {"region": "check", "config": "baseline", "text": "T Auto-export", "ok": False, "cer": 0.1818, "ms": 40.0}]
        s = t.summarize_config(rows, "save")
        self.assertEqual(s["n"], 3); self.assertEqual(s["exact"], 2); self.assertEqual(s["exact_rate"], round(2 / 3, 4))
        self.assertEqual(s["cer_median"], 0.0); self.assertEqual(s["ms_median"], 20.0)
        self.assertEqual(len(s["texts"]), 3)
        self.assertEqual(t.summarize_config(rows, "title")["n"], 0)

    def test_configs_list(self):
        names = [c[0] for c in t.configs()]
        for n in ("baseline_rgb_psm6", "sparse_rgb_psm11", "single_rgb_psm7", "up2_psm6", "up3_psm11", "gray_psm6", "thr_psm11"):
            self.assertIn(n, names)
        self.assertEqual(len(names), len(set(names)))

    def test_regions_and_expected(self):
        self.assertEqual(set(t.REGIONS), {"title", "save", "clear", "check"})
        self.assertEqual(t.EXPECTED["save"], "Save"); self.assertEqual(t.EXPECTED["clear"], "Clear"); self.assertEqual(t.EXPECTED["check"], "Auto-export")
        self.assertEqual(t.REGIONS["save"], [20, 56, 64, 30])


if __name__ == "__main__":
    unittest.main()
