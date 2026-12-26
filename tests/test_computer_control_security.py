"""Security regression tests for computer-control confirmation propagation."""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import computer_control as cc


def view_with_button():
    return {
        "view": {
            "scene": {
                "nodes": [
                    {"id": "save", "bounds": [10, 20, 30, 40], "kind": "button", "name": "Save"}
                ]
            }
        }
    }


class ClickElementConsentTests(unittest.TestCase):
    def setUp(self):
        self.old = os.environ.get(cc.INPUT_ENV)
        os.environ[cc.INPUT_ENV] = "1"

    def tearDown(self):
        if self.old is None:
            os.environ.pop(cc.INPUT_ENV, None)
        else:
            os.environ[cc.INPUT_ENV] = self.old

    def test_explicit_false_is_not_upgraded_to_true(self):
        with mock.patch.object(cc, "_is_windows", return_value=False):
            with self.assertRaises(cc.ComputerControlError) as caught:
                cc.click_element(view_with_button(), "save", confirm=False)
        self.assertEqual(caught.exception.code, "INPUT_DISABLED")

    def test_true_confirmation_reaches_platform_check(self):
        with mock.patch.object(cc, "_is_windows", return_value=False):
            with self.assertRaises(cc.ComputerControlError) as caught:
                cc.click_element(view_with_button(), "save", confirm=True)
        self.assertEqual(caught.exception.code, "NOT_WINDOWS")

    def test_focus_requires_explicit_confirmation(self):
        with mock.patch.object(cc, "_is_windows", return_value=False):
            with self.assertRaises(cc.ComputerControlError) as caught:
                cc.focus_window(123, confirm=False)
        self.assertEqual(caught.exception.code, "INPUT_DISABLED")

    def test_confirmed_focus_reaches_platform_check(self):
        with mock.patch.object(cc, "_is_windows", return_value=False):
            with self.assertRaises(cc.ComputerControlError) as caught:
                cc.focus_window(123, confirm=True)
        self.assertEqual(caught.exception.code, "NOT_WINDOWS")

    def test_missing_bounds_fails_closed(self):
        view = {"scene": {"nodes": [{"id": "save", "name": "Save"}]}}
        with self.assertRaises(cc.ComputerControlError) as caught:
            cc.click_element(view, "save", confirm=True)
        self.assertEqual(caught.exception.code, "NODE_NOT_FOUND")


if __name__ == "__main__":
    unittest.main()
