"""Tests for core/ui_resolver.py."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import ui_resolver as r


class TruncateTests(unittest.TestCase):
    def test_no_truncation(self):
        nodes = [{"id": i} for i in range(5)]
        out, meta = r.truncate_nodes(nodes, max_nodes=10)
        self.assertEqual(len(out), 5)
        self.assertFalse(meta["truncated"])
        self.assertEqual(meta["total_count"], 5)
        self.assertEqual(meta["returned"], 5)

    def test_truncation(self):
        nodes = [{"id": i} for i in range(10)]
        out, meta = r.truncate_nodes(nodes, max_nodes=3)
        self.assertEqual(len(out), 3)
        self.assertTrue(meta["truncated"])
        self.assertEqual(meta["total_count"], 10)
        self.assertEqual(meta["returned"], 3)
        self.assertEqual(meta["max_nodes"], 3)

    def test_exact_boundary(self):
        nodes = [{"id": i} for i in range(5)]
        out, meta = r.truncate_nodes(nodes, max_nodes=5)
        self.assertEqual(len(out), 5)
        self.assertFalse(meta["truncated"])


class DisambiguateTests(unittest.TestCase):
    def test_single_match(self):
        nodes = [{"name": "Save", "bounds": [0, 0, 10, 10]},
                 {"name": "Cancel", "bounds": [20, 0, 10, 10]}]
        res = r.disambiguate(nodes, name="Save")
        self.assertEqual(res["name"], "Save")

    def test_no_match(self):
        nodes = [{"name": "Save", "bounds": [0, 0, 10, 10]}]
        res = r.disambiguate(nodes, name="Delete")
        self.assertIsNone(res)

    def test_point_disambiguation(self):
        nodes = [{"name": "Btn", "bounds": [0, 0, 10, 10]},
                 {"name": "Btn", "bounds": [20, 0, 10, 10]}]
        res = r.disambiguate(nodes, name="Btn", x=25, y=5)
        self.assertEqual(res["bounds"], [20, 0, 10, 10])

    def test_role_disambiguation(self):
        nodes = [{"name": "OK", "kind": "button", "bounds": [0, 0, 10, 10]},
                 {"name": "OK", "kind": "text", "bounds": [20, 0, 10, 10]}]
        res = r.disambiguate(nodes, name="OK", role="button")
        self.assertEqual(res["kind"], "button")

    def test_empty_nodes(self):
        self.assertIsNone(r.disambiguate([], name="X"))

    def test_smallest_area_fallback(self):
        nodes = [{"name": "Btn", "bounds": [0, 0, 5, 5]},
                 {"name": "Btn", "bounds": [0, 0, 20, 20]}]
        res = r.disambiguate(nodes, name="Btn")
        self.assertEqual(res["bounds"], [0, 0, 5, 5])


if __name__ == "__main__":
    unittest.main()