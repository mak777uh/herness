"""Offline contract tests for the fixture-only screenshot capture helper."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import computer_control_capture_fixture as capture


class FixtureCaptureAllowlistTests(unittest.TestCase):
    def test_only_two_exact_fixture_titles_are_allowed(self):
        self.assertTrue(capture.is_allowed_fixture_title("Herness Computer Control Fixture"))
        self.assertTrue(capture.is_allowed_fixture_title("Herness Computer Control WinForms Fixture"))
        self.assertFalse(capture.is_allowed_fixture_title("Notepad"))
        self.assertFalse(capture.is_allowed_fixture_title("Herness Computer Control Fixture - Personal data"))

    def test_selects_exact_title_not_substring(self):
        windows = [
            {"hwnd": 10, "title": "Herness Computer Control Fixture"},
            {"hwnd": 11, "title": "Herness Computer Control Fixture - Personal"},
        ]
        self.assertEqual(
            capture.select_fixture_window(windows, title="Herness Computer Control Fixture")["hwnd"],
            10,
        )

    def test_refuses_unapproved_title(self):
        with self.assertRaisesRegex(ValueError, "FIXTURE_TITLE_NOT_ALLOWED"):
            capture.select_fixture_window([], title="Notepad")

    def test_missing_and_duplicate_fixture_windows_fail_closed(self):
        with self.assertRaisesRegex(LookupError, "FIXTURE_WINDOW_NOT_FOUND"):
            capture.select_fixture_window([], title="Herness Computer Control Fixture")
        windows = [
            {"hwnd": 10, "title": "Herness Computer Control Fixture"},
            {"hwnd": 11, "title": "Herness Computer Control Fixture"},
        ]
        with self.assertRaisesRegex(LookupError, "FIXTURE_WINDOW_NOT_UNIQUE"):
            capture.select_fixture_window(windows, title="Herness Computer Control Fixture")

    def test_hwnd_must_match_the_exact_fixture(self):
        windows = [{"hwnd": 10, "title": "Herness Computer Control Fixture"}]
        with self.assertRaisesRegex(LookupError, "FIXTURE_WINDOW_NOT_FOUND"):
            capture.select_fixture_window(windows, title="Herness Computer Control Fixture", hwnd=12)

    def test_capture_is_read_only(self):
        source = (ROOT / "tools" / "computer_control_capture_fixture.py").read_text(encoding="utf-8")
        self.assertIn("cc.screenshot_png", source)
        self.assertNotIn("cc.click(", source)
        self.assertNotIn("cc.type_text(", source)
        self.assertNotIn("cc.focus_window(", source)


if __name__ == "__main__":
    unittest.main()
