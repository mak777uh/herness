"""Tests for the Tesseract TSV OCR adapter (no desktop interaction)."""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import windows_ocr


SAMPLE_TSV = (
    "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"
    "5\t1\t1\t1\t1\t1\t10\t20\t30\t12\t90.0\tSave\n"
    "5\t1\t1\t1\t1\t2\t45\t20\t40\t12\t80.0\tbutton\n"
    "5\t1\t1\t1\t2\t1\t10\t50\t25\t12\t70.0\tReady\n"
    "5\t1\t1\t1\t2\t2\t40\t50\t20\t12\t-1\t\n"
)


class TSVParsingTests(unittest.TestCase):
    def test_groups_words_and_unions_rectangles_per_line(self):
        result = windows_ocr._parse_tsv(SAMPLE_TSV)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["text"], "Save button")
        self.assertEqual(result[0]["rect"], [10, 20, 75, 12])
        self.assertEqual(result[0]["confidence"], 85.0)
        self.assertEqual(result[1]["rect"], [10, 50, 25, 12])

    def test_missing_header_returns_empty(self):
        self.assertEqual(windows_ocr._parse_tsv("a\tb\n1\t2\n"), [])

    def test_empty_tsv_returns_empty(self):
        self.assertEqual(windows_ocr._parse_tsv("\n"), [])


class OCRInvocationTests(unittest.TestCase):
    def test_empty_png_does_not_launch_tesseract(self):
        with mock.patch.object(windows_ocr.subprocess, "run") as run:
            self.assertEqual(windows_ocr.ocr_png(b""), [])
            run.assert_not_called()

    def test_language_selection_is_passed_to_tesseract(self):
        completed = subprocess.CompletedProcess(
            args=["tesseract"], returncode=0, stdout=SAMPLE_TSV, stderr=""
        )
        with mock.patch.object(windows_ocr, "_tesseract_exe", return_value="/fake/tesseract"), \
             mock.patch.object(windows_ocr.subprocess, "run", return_value=completed) as run:
            windows_ocr.ocr_png(b"synthetic-png-bytes", lang="rus+eng")
        self.assertIn("rus+eng", run.call_args.args[0])

    def test_runs_tsv_mode_and_returns_bounding_boxes(self):
        completed = subprocess.CompletedProcess(
            args=["tesseract"], returncode=0, stdout=SAMPLE_TSV, stderr=""
        )
        with mock.patch.object(windows_ocr, "_tesseract_exe", return_value="/fake/tesseract"), \
             mock.patch.object(windows_ocr.subprocess, "run", return_value=completed) as run:
            result = windows_ocr.ocr_png(b"synthetic-png-bytes")
        self.assertIn("tsv", run.call_args.args[0])
        self.assertEqual(result[0]["text"], "Save button")
        self.assertEqual(result[0]["rect"], [10, 20, 75, 12])


if __name__ == "__main__":
    unittest.main()
