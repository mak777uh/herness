"""Running a procedure: steps, conditions, and the fact a step provides."""

from __future__ import annotations

import unittest

from nomos import run
from nomos.store import Registry


class RunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()

    def test_a_procedure_with_its_trigger_runs_to_the_end(self):
        report = run.run(self.registry.get("model-erasure-procedure"), ["request_received"])
        self.assertEqual(report["status"], "completed")
        self.assertIn("erase_personal_data", report["performed"])

    def test_without_the_trigger_every_step_is_blocked(self):
        report = run.run(self.registry.get("model-erasure-procedure"), [])
        self.assertEqual(report["status"], "blocked")
        self.assertEqual(report["performed"], [])

    def test_a_step_provides_the_fact_the_next_step_needs(self):
        report = run.run(self.registry.get("model-erasure-procedure"), ["request_received"])
        statuses = {step["step"]: step["status"] for step in report["trace"]}
        self.assertEqual(statuses["a3"], "done")
        self.assertEqual(statuses["a4"], "done")

    def test_a_missing_downstream_condition_makes_the_run_partial(self):
        report = run.run(self.registry.get("model-breach-procedure"), ["breach_known"])
        self.assertEqual(report["status"], "partial")
        statuses = {step["step"]: step["status"] for step in report["trace"]}
        self.assertEqual(statuses["a3"], "skipped")

    def test_a_run_keeps_the_implements_link_visible(self):
        report = run.run(self.registry.get("model-erasure-procedure"), ["request_received"])
        self.assertIn("uk-gdpr-art-17-1", report["implements"])

    def test_the_run_states_its_boundary(self):
        report = run.run(self.registry.get("model-erasure-procedure"), ["request_received"])
        self.assertIn("NC-21", {nc["code"] for nc in report["not_claimed"]})

    def test_the_run_is_deterministic(self):
        first = run.run(self.registry.get("model-erasure-procedure"), ["request_received"])
        second = run.run(self.registry.get("model-erasure-procedure"), ["request_received"])
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
