"""Cell relations and signals."""

from __future__ import annotations

import unittest

from helpers import make_module, registry

from nomos import cellcheck


class RelateTests(unittest.TestCase):
    def test_same_force_and_conditions_are_equal(self):
        a = make_module("a", conditions=["consent_given"])
        b = make_module("b", conditions=["consent_given"])
        self.assertEqual(cellcheck.relate(a.atoms[0], b.atoms[0]), "equal")

    def test_extra_conditions_make_a_subset(self):
        a = make_module("a", conditions=["consent_given"])
        b = make_module("b", conditions=["consent_given", "specific_purpose"])
        self.assertEqual(cellcheck.relate(a.atoms[0], b.atoms[0]), "subset")

    def test_missing_conditions_make_a_superset(self):
        a = make_module("a", conditions=["consent_given", "specific_purpose"])
        b = make_module("b", conditions=["consent_given"])
        self.assertEqual(cellcheck.relate(a.atoms[0], b.atoms[0]), "superset")

    def test_overlapping_conditions_intersect(self):
        a = make_module("a", conditions=["consent_given", "specific_purpose"])
        b = make_module("b", conditions=["consent_given", "contract_needed"])
        self.assertEqual(cellcheck.relate(a.atoms[0], b.atoms[0]), "intersects")

    def test_a_different_direction_is_not_a_relationship(self):
        a = make_module("a", counterparty="controller")
        b = make_module("b", counterparty="processor")
        self.assertEqual(cellcheck.relate(a.atoms[0], b.atoms[0]), "no_relationship")

    def test_a_different_force_is_not_a_relationship(self):
        a = make_module("a")
        b = make_module("b", relation="privilege")
        self.assertEqual(cellcheck.relate(a.atoms[0], b.atoms[0]), "no_relationship")


class CheckTests(unittest.TestCase):
    def test_a_right_without_a_correlative_duty_is_flagged(self):
        right = make_module("right", relation="right", bearer="data_subject", counterparty="controller")
        findings = cellcheck.check(registry([right]))
        self.assertIn("X1_CORRELATIVE_UNENCODED", {f["code"] for f in findings})

    def test_a_right_with_its_duty_is_clean(self):
        right = make_module("right", relation="right", bearer="data_subject", counterparty="controller")
        duty = make_module("duty", relation="duty", bearer="controller", counterparty="data_subject")
        findings = cellcheck.check(registry([right, duty]))
        self.assertNotIn("X1_CORRELATIVE_UNENCODED", {f["code"] for f in findings})

    def test_a_cell_no_stack_uses_is_flagged(self):
        module = make_module("m")
        findings = cellcheck.check(registry([module]), {"other_action"})
        self.assertIn("X2_DEAD_CELL", {f["code"] for f in findings})

    def test_a_cell_a_stack_uses_is_not_dead(self):
        module = make_module("m")
        findings = cellcheck.check(registry([module]), {"process_personal_data"})
        self.assertNotIn("X2_DEAD_CELL", {f["code"] for f in findings})

    def test_relations_report_is_deterministic(self):
        reg = registry([make_module("a"), make_module("b")])
        self.assertEqual(cellcheck.relations(reg), cellcheck.relations(reg))


if __name__ == "__main__":
    unittest.main()
