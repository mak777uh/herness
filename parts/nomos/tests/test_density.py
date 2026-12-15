"""Density: a second candidate in the same slot, and the leaderboard that shows it."""

from __future__ import annotations

import unittest

from helpers import ROOT

from nomos import compat, compete
from nomos.stack import load_stack
from nomos.store import Registry


class DensityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()
        cls.raw = load_stack(ROOT / "stacks" / "density.stack.json")

    def test_the_stack_is_clean(self):
        report = compat.check_modules(self.registry, self.raw["modules"], self.raw.get("origin"))
        self.assertIn(report["verdict"], ("COMPATIBLE", "RESOLVED"))
        self.assertEqual(report["assembly"], "complete", report["gaps"])

    def test_the_fine_slot_has_two_candidates(self):
        board = compete.leaderboard(self.raw, self.registry)
        rows = board["leaderboard"]
        slots = {row["slot"] for row in rows}
        self.assertIn("impose_fine", slots)
        fine_rows = [row for row in rows if row["slot"] == "impose_fine"]
        self.assertGreaterEqual(len({row["candidate"] for row in fine_rows}), 2)

    def test_the_fast_procedure_closes_the_breach_gap(self):
        modules = [self.registry.get("uk-gdpr-art-33-1"), self.registry.get("model-breach-procedure-fast")]
        codes = {gap["code"] for gap in compat.gap_analysis(self.registry, modules)}
        self.assertNotIn("C6_GAP_PROCEDURE", codes)

    def test_the_severe_fine_closes_the_sanction_gap(self):
        modules = [self.registry.get("model-no-sale"), self.registry.get("model-fine-severe")]
        codes = {gap["code"] for gap in compat.gap_analysis(self.registry, modules)}
        self.assertNotIn("C6_GAP_SANCTION", codes)

    def test_each_procedure_runs_to_the_performance(self):
        from nomos import run

        standard = run.run(self.registry.get("model-breach-procedure"), ["breach_known"])
        fast = run.run(self.registry.get("model-breach-procedure-fast"), ["breach_known"])
        self.assertEqual(standard["status"], "partial")
        self.assertEqual(fast["status"], "partial")
        self.assertIn("notify_breach", fast["performed"])
        self.assertIn("notify_breach", standard["performed"])

    def test_the_board_is_deterministic(self):
        first = compete.leaderboard(self.raw, self.registry)
        second = compete.leaderboard(self.raw, self.registry)
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
