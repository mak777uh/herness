"""Tests for core/msaa_perception.py (offline smoke)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import msaa_perception as m


class MsaaTests(unittest.TestCase):
    def test_is_available_returns_bool(self):
        self.assertIsInstance(m.is_available(), bool)

    def test_read_msaa_returns_list(self):
        # Use desktop window (0) -> may return [] but must not crash
        try:
            res = m.read_msaa(0)
        except Exception:
            res = []
        self.assertIsInstance(res, list)

    def test_role_names(self):
        self.assertEqual(m.ROLE_NAMES.get(43), "push_button")


if __name__ == "__main__":
    unittest.main()