"""The rules extraction baseline, scored on structure."""

from __future__ import annotations

import unittest

from helpers import registry

from nomos import extract
from nomos.store import Registry


class ProposeTests(unittest.TestCase):
    def test_a_duty_is_proposed_as_an_obligation(self):
        proposal = extract.propose("The controller shall erase the personal data.")
        self.assertEqual(proposal.relation, "duty")
        self.assertEqual(proposal.force, "O")
        self.assertEqual(proposal.action_class, "erase_personal_data")

    def test_a_prohibition_is_negated(self):
        proposal = extract.propose("The controller shall not disclose personal data.")
        self.assertEqual(proposal.force, "F")
        self.assertTrue(proposal.negated)

    def test_a_permission_is_a_privilege(self):
        proposal = extract.propose("The data subject may request access to personal data.")
        self.assertEqual(proposal.relation, "privilege")
        self.assertEqual(proposal.force, "P")

    def test_the_proposal_keeps_the_quote_verbatim(self):
        sentence = "The controller shall erase the personal data."
        self.assertEqual(extract.propose(sentence).quote, sentence)

    def test_a_condition_clause_becomes_a_token(self):
        proposal = extract.propose("The controller shall erase personal data if the request is received.")
        self.assertTrue(proposal.conditions)
        self.assertTrue(proposal.conditions[0].startswith("the_request") or "request" in proposal.conditions[0])


class EvaluateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()

    def test_the_canadian_source_is_scored(self):
        report = extract.evaluate_source(self.registry, "ca-pipeda")
        expected = sum(len(module.atoms) for module in self.registry.modules if module.source == "ca-pipeda")
        self.assertEqual(report["gold_atoms"], expected)
        self.assertGreaterEqual(report["macro_accuracy"], 0.0)
        self.assertLessEqual(report["macro_accuracy"], 1.0)
        self.assertLessEqual(report["matched_atoms"], report["gold_atoms"])

    def test_the_report_states_its_boundary(self):
        report = extract.evaluate_source(self.registry, "ca-pipeda")
        self.assertEqual(len(report["not_claimed"]), 3)

    def test_the_evaluation_is_deterministic(self):
        first = extract.evaluate_source(self.registry, "ca-pipeda")
        second = extract.evaluate_source(self.registry, "ca-pipeda")
        self.assertEqual(first, second)

    def test_an_unknown_source_is_refused(self):
        with self.assertRaises(ValueError):
            extract.evaluate_source(self.registry, "nope")


if __name__ == "__main__":
    unittest.main()
