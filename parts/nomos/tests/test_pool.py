"""Pool coverage maps."""

from __future__ import annotations

import unittest

from helpers import ROOT

from nomos import pool
from nomos.store import Registry


class PoolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()
        cls.report = pool.report(cls.registry)

    def test_all_orders_are_listed(self):
        expected = {module.jurisdiction for module in self.registry.modules}
        self.assertEqual(set(self.report["orders"]), expected)

    def test_totals_match_the_registry(self):
        totals = self.report["totals"]
        self.assertEqual(totals["modules"], len(self.registry.modules))
        self.assertEqual(totals["atoms"], sum(len(m.atoms) for m in self.registry.modules))
        self.assertEqual(totals["sources"], len(self.registry.sources))

    def test_process_class_is_covered_by_several_orders(self):
        coverage = self.report["coverage"]["process_personal_data"]
        self.assertGreaterEqual(len(coverage["covered_by"]), 3)

    def test_missing_in_is_computed_for_every_class(self):
        for cls, row in self.report["coverage"].items():
            self.assertEqual(
                set(row["covered_by"]) | set(row["missing_in"]),
                set(self.report["orders"]),
                cls,
            )

    def test_report_is_deterministic(self):
        self.assertEqual(self.report, pool.report(self.registry))

    def test_render_is_human_readable(self):
        text = pool.render(self.report)
        self.assertIn("coverage by action class", text)
        self.assertIn("NC-12", text)


if __name__ == "__main__":
    unittest.main()
