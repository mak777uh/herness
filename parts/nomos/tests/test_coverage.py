"""Coverage against a declared universe of cases, and independence relative to it."""

from __future__ import annotations

import unittest

from helpers import make_module, registry

from nomos import coverage

UC = {
    "schema": "nomos.uc/1",
    "id": "test",
    "questions": [
        {
            "id": "q-process",
            "question": "May the controller process personal data?",
            "actor": "controller",
            "action_class": "process_personal_data",
            "object": "personal_data",
            "expected": "P",
            "conditions": ["consent_given"],
        }
    ],
}


class CoverageTests(unittest.TestCase):
    def test_a_matching_atom_covers_the_question(self):
        module = make_module("m", relation="privilege", conditions=["consent_given"])
        report = coverage.evaluate(registry([module]), UC)
        self.assertEqual(report["covered"], 1)
        self.assertEqual(report["coverage"], 1.0)
        self.assertEqual(report["missing"], [])

    def test_an_atom_needing_more_than_the_case_does_not_cover(self):
        module = make_module("m", relation="privilege", conditions=["consent_given", "specific_purpose"])
        report = coverage.evaluate(registry([module]), UC)
        self.assertEqual(report["covered"], 0)
        self.assertEqual(report["missing"], ["q-process"])

    def test_a_different_force_does_not_cover(self):
        module = make_module("m", relation="duty", conditions=["consent_given"])
        report = coverage.evaluate(registry([module]), UC)
        self.assertEqual(report["covered"], 0)

    def test_actors_are_normalised_through_the_crosswalk(self):
        module = make_module("m", relation="privilege", bearer="organization", conditions=["consent_given"])
        report = coverage.evaluate(registry([module]), UC)
        self.assertEqual(report["covered"], 1)

    def test_a_duplicate_atom_is_redundant_relative_to_the_universe(self):
        left = make_module("left", relation="privilege", conditions=["consent_given"])
        right = make_module("right", relation="privilege", conditions=["consent_given"])
        report = coverage.evaluate(registry([left, right]), UC)
        self.assertEqual(report["covered"], 1)
        # each is removable given the other: redundancy is per-atom, not per-pair
        self.assertEqual(len(report["redundant"]), 2)

    def test_an_atom_that_answers_nothing_is_redundant(self):
        module = make_module("m", relation="duty")
        report = coverage.evaluate(registry([module]), UC)
        self.assertIn("m#a1", report["redundant"])

    def test_a_universe_without_questions_is_refused(self):
        with self.assertRaises(ValueError):
            coverage.evaluate(registry([make_module("m")]), {"schema": "nomos.uc/1", "questions": []})

    def test_a_required_encoding_is_not_satisfied_by_a_case_fact(self):
        uc = {
            "schema": "nomos.uc/1",
            "id": "deadline",
            "questions": [{
                "id": "q-deadline", "question": "Is there a deadline?",
                "actor": "controller", "action_class": "notify_breach",
                "object": "personal_data_breach", "expected": "O",
                "conditions": ["breach_known"], "requires": ["within_72_hours"],
            }],
        }
        module = make_module("m", action_class="notify_breach", obj="personal_data_breach",
                             verb="notify", conditions=["breach_known"])
        report = coverage.evaluate(registry([module]), uc)
        self.assertEqual(report["covered"], 0)

    def test_all_universes_are_reported_side_by_side(self):
        from nomos import store

        payload = coverage.evaluate_all(store.Registry.load())
        spheres = {row["uc"] for row in payload["spheres"]}
        self.assertEqual(spheres, {"data-protection", "procedure"})

    def test_the_repository_universe_has_the_expected_shape(self):
        from nomos import store

        report = coverage.evaluate(store.Registry.load())
        self.assertEqual(report["questions"], 16)
        self.assertGreaterEqual(report["covered"], 1)
        self.assertLessEqual(report["coverage"], 1.0)


if __name__ == "__main__":
    unittest.main()
