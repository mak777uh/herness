"""Equivalence: comparing a candidate stack against a reference."""

from __future__ import annotations

import unittest

from helpers import ROOT, make_module, registry

from nomos import equivalence
from nomos.stack import load_stack
from nomos.store import Registry


class AtomEquivalenceTests(unittest.TestCase):
    def compare(self, reference, candidate, crosswalk=None):
        reg = registry([reference, candidate])
        if crosswalk is not None:
            reg.crosswalk = crosswalk
        return equivalence.compare([reference.id], [candidate.id], reg, reg.crosswalk)

    def test_same_norm_is_equivalent(self):
        report = self.compare(make_module("ref"), make_module("cand"))
        self.assertEqual(report["verdict"], "EQUIVALENT")
        self.assertEqual(report["counts"]["EQUAL"], 1)

    def test_more_conditions_is_narrower(self):
        report = self.compare(make_module("ref"), make_module("cand", conditions=["extra"]))
        self.assertEqual(report["rows"][0]["relation"], "NARROWER")
        self.assertEqual(report["verdict"], "EQUIVALENT_WITH_DEVIATIONS")

    def test_fewer_conditions_is_broader(self):
        report = self.compare(make_module("ref", conditions=["a", "b"]), make_module("cand", conditions=["a"]))
        self.assertEqual(report["rows"][0]["relation"], "BROADER")

    def test_different_force_is_divergent(self):
        report = self.compare(make_module("ref", relation="duty"), make_module("cand", relation="privilege"))
        self.assertEqual(report["rows"][0]["relation"], "DIFFERENT")
        self.assertEqual(report["verdict"], "DIVERGENT")

    def test_quantity_difference_is_divergent(self):
        ref = make_module("ref")
        cand = make_module("cand")
        object.__setattr__(cand.atoms[0], "quantity", {"deadline_hours": 72})
        report = self.compare(ref, cand)
        self.assertEqual(report["rows"][0]["relation"], "DIFFERENT")

    def test_missing_counterpart_is_divergent(self):
        report = self.compare(make_module("ref", action_class="notify_breach"), make_module("cand"))
        self.assertEqual(report["rows"][0]["relation"], "MISSING")
        self.assertEqual(report["verdict"], "DIVERGENT")

    def test_extra_candidate_atom_is_reported(self):
        report = self.compare(make_module("ref"), make_module("cand", action_class="other_action"))
        relations = {row["relation"] for row in report["rows"]}
        self.assertIn("EXTRA", relations)

    def test_actor_mapping_makes_operator_and_controller_comparable(self):
        ref = make_module("ref", bearer="controller")
        cand = make_module("cand", bearer="operator")
        without = self.compare(ref, cand)
        self.assertEqual(without["rows"][0]["relation"], "MISSING")
        with_map = self.compare(ref, cand, crosswalk={"actors": {"operator": "controller"}})
        self.assertEqual(with_map["rows"][0]["relation"], "EQUAL")

    def test_a_sub_act_is_narrower(self):
        ref = make_module("ref", action_class="process_personal_data")
        cand = make_module("cand", action_class="collect_personal_data")
        crosswalk = {
            "actors": {},
            "actions": {"process_personal_data": ["collect_personal_data"]},
        }
        report = self.compare(ref, cand, crosswalk=crosswalk)
        self.assertEqual(report["rows"][0]["relation"], "NARROWER")
        self.assertIn("sub-act", report["rows"][0]["detail"])

    def test_an_unmapped_act_is_still_missing(self):
        ref = make_module("ref", action_class="process_personal_data")
        cand = make_module("cand", action_class="notify_breach")
        report = self.compare(ref, cand)
        self.assertEqual(report["rows"][0]["relation"], "MISSING")

    def test_report_states_its_boundary(self):
        report = self.compare(make_module("ref"), make_module("cand"))
        codes = {nc["code"] for nc in report["not_claimed"]}
        self.assertEqual(codes, {"NC-10", "NC-11"})


class RealCorpusEquivalenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()

    def test_consent_basis_differs_between_orders(self):
        uk = self.registry.get("uk-gdpr-art-6-1-a")
        ru = self.registry.get("ru-152fz-art-6-1-1")
        report = equivalence.compare([uk.id], [ru.id], self.registry, self.registry.crosswalk)
        self.assertEqual(report["verdict"], "EQUIVALENT_WITH_DEVIATIONS")
        self.assertIn(report["rows"][0]["relation"], ("NARROWER", "BROADER"))

    def test_russian_stack_against_uk_reference_is_divergent_on_coverage(self):
        reference = load_stack(ROOT / "stacks" / "uk-dp-core.stack.json")
        candidate = load_stack(ROOT / "stacks" / "ru-processing.stack.json")
        report = equivalence.compare(reference["modules"], candidate["modules"], self.registry, self.registry.crosswalk)
        self.assertEqual(report["verdict"], "DIVERGENT")
        self.assertGreater(report["counts"]["MISSING"], 0)

    def test_access_rights_are_equal_across_orders(self):
        uk = self.registry.get("uk-gdpr-art-15-1")
        ru = self.registry.get("ru-152fz-art-14-1")
        report = equivalence.compare([uk.id], [ru.id], self.registry, self.registry.crosswalk)
        self.assertEqual(report["verdict"], "EQUIVALENT")
        self.assertEqual(report["rows"][0]["relation"], "EQUAL")

    def test_erasure_grounds_differ(self):
        uk = self.registry.get("uk-gdpr-art-17-1")
        ru = self.registry.get("ru-152fz-art-21-4")
        report = equivalence.compare([uk.id], [ru.id], self.registry, self.registry.crosswalk)
        self.assertEqual(report["verdict"], "DIVERGENT")
        self.assertEqual(report["rows"][0]["relation"], "DIFFERENT")

    def test_canadian_stack_matches_uk_slots_but_diverges_on_terms(self):
        reference = load_stack(ROOT / "stacks" / "uk-dp-core.stack.json")
        candidate = load_stack(ROOT / "stacks" / "ca-processing.stack.json")
        report = equivalence.compare(reference["modules"], candidate["modules"], self.registry, self.registry.crosswalk)
        self.assertEqual(report["verdict"], "DIVERGENT")
        # the sub-act taxonomy turns what would be MISSING into a named difference
        self.assertGreater(report["counts"]["DIFFERENT"], 0)


if __name__ == "__main__":
    unittest.main()
