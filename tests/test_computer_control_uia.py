"""Tests for core/computer_control_uia.py (comtypes UIA collector)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import computer_control_uia as cuia


class UiaCollectorTests(unittest.TestCase):
    def test_available_returns_bool(self):
        self.assertIsInstance(cuia.available(), bool)

    def test_capture_returns_dict(self):
        res = cuia.capture(hwnd=0, timeout_ms=3000)
        self.assertIsInstance(res, dict)
        self.assertIn("ok", res)

    def test_python_exe_resolution(self):
        # either venv or bundled
        py = cuia._python_exe()
        # may be None if comtypes not installed anywhere
        if py is not None:
            self.assertTrue(Path(py).is_file())


if __name__ == "__main__":
    unittest.main()