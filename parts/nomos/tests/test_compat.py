"""Deontic derivation, the conflict matrix, and precedence."""

from __future__ import annotations

import unittest

from helpers import make_module, registry

from nomos import compat
from nomos.model import RELATIONS
from nomos.precedence import resolve


class DeonticTests(unittest.TestCase):
    def test_duty_is_obligation(self):
        self.assertEqual(make_module("m", relation="duty").atoms[0].deontic, "O")

    def test_negated_duty_is_prohibition(self):
        self.assertEqual(make_module("m", relation="duty", negated=True).atoms[0].deontic, "F")

    def test_privilege_is_permission(self):
        self.assertEqual(make_module("m", relation="privilege").atoms[0].deontic, "P")

    def test_negated_privilege_is_permission_to_omit(self):
        self.assertEqual(make_module("m", relation="privilege", negated=True).atoms[0].deontic, "P_NOT")

    def test_right_binds_the_counterparty(self):
        atom = make_module("m", relation="right", bearer="data_subject", counterparty="controller").atoms[0]
        self.assertEqual(atom.deontic, "O")
        self.assertEqual(atom.actor, "controller")

    def test_power_carries_no_deontic_force(self):
        atom = make_module("m", relation="power", bearer="supervisory_authority").atoms[0]
        self.assertEqual(atom.deontic, "NONE")

    def test_every_relation_has_a_defined_force(self):
        for relation in RELATIONS:
            atom = make_module("m", relation=relation).atoms[0]
            self.assertIn(atom.deontic, ("O", "F", "P", "P_NOT", "NONE"))


class MatrixTests(unittest.TestCase):
    def pair(self, a, b):
        return compat.check_pair(a, a.atoms[0], b, b.atoms[0])

    def test_duty_versus_prohibition_is_a_conflict(self):
        result = self.pair(make_module("a"), make_module("b", negated=True))
        self.assertEqual(result.verdict, "CONFLICT")
        self.assertEqual(result.kind, "contradiction")

    def test_duty_versus_permission_to_omit_is_a_conflict(self):
        result = self.pair(make_module("a"), make_module("b", relation="privilege", negated=True))
        self.assertEqual(result.kind, "contradiction")

    def test_prohibition_versus_permission_is_a_permission_conflict(self):
        result = self.pair(make_module("a", negated=True), make_module("b", relation="privilege"))
        self.assertEqual(result.kind, "permission_conflict")

    def test_duty_versus_permission_is_not_a_conflict(self):
        self.assertIsNone(self.pair(make_module("a"), make_module("b", relation="privilege")))

    def test_two_prohibitions_coexist(self):
        self.assertIsNone(self.pair(make_module("a", negated=True), make_module("b", negated=True)))

    def test_weak_permission_loses_to_a_prohibition(self):
        prohibition = make_module("p", negated=True)
        permission = make_module("c", relation="privilege")
        object.__setattr__(permission.atoms[0], "strength", "weak")
        result = self.pair(prohibition, permission)
        self.assertEqual(result.verdict, "RESOLVED")
        self.assertEqual(result.resolution["rule"], "weak_permission")
        self.assertEqual(result.resolution["winner"], "a")

    def test_strong_permission_conflicts_with_a_prohibition(self):
        self.assertEqual(self.pair(make_module("p", negated=True), make_module("c", relation="privilege")).verdict, "CONFLICT")

    def test_cross_order_cumulative_obligations_are_compatible(self):
        first = make_module("a", jurisdiction="UK")
        second = make_module("b", jurisdiction="RU")
        result = self.pair(first, second)
        self.assertEqual(result.verdict, "COMPATIBLE")
        self.assertEqual(result.kind, "cumulative_obligation")

    def test_overlapping_permissions_need_a_named_basis(self):
        result = self.pair(
            make_module("a", relation="privilege", conditions=["consent_given"]),
            make_module("b", relation="privilege", conditions=["contract_needed"]),
        )
        self.assertEqual(result.kind, "duplicate_basis")
        self.assertEqual(result.verdict, "UNDETERMINED")

    def test_alternative_bases_are_not_a_defect(self):
        result = self.pair(
            make_module("a", relation="privilege", conditions=["consent_given"], alternative=True),
            make_module("b", relation="privilege", conditions=["contract_needed"], alternative=True),
        )
        self.assertEqual(result.verdict, "COMPATIBLE")

    def test_disjoint_conditions_are_not_comparable(self):
        a = make_module("a", conditions=["consent_given"])
        b = make_module("b", negated=True, conditions=["consent_withdrawn"])
        self.assertIsNone(self.pair(a, b))

    def test_negated_literal_is_disjoint(self):
        a = make_module("a", conditions=["consent_given"])
        b = make_module("b", negated=True, conditions=["not:consent_given"])
        self.assertIsNone(self.pair(a, b))

    def test_different_action_classes_are_not_comparable(self):
        a = make_module("a", action_class="process_personal_data")
        b = make_module("b", negated=True, action_class="notify_breach")
        self.assertIsNone(self.pair(a, b))

    def test_object_subsumption_makes_pairs_comparable(self):
        a = make_module("a", obj="personal_data")
        b = make_module("b", negated=True, obj="special_category_data")
        self.assertIsNotNone(self.pair(a, b))

    def test_different_actors_are_not_comparable(self):
        a = make_module("a", bearer="controller")
        b = make_module("b", negated=True, bearer="processor")
        self.assertIsNone(self.pair(a, b))

    def test_any_actor_matches_everyone(self):
        a = make_module("a", bearer="any")
        b = make_module("b", negated=True, bearer="processor")
        self.assertIsNotNone(self.pair(a, b))

    def test_cross_jurisdiction_is_undetermined_not_compatible(self):
        a = make_module("a", jurisdiction="UK")
        b = make_module("b", jurisdiction="RU", negated=True)
        result = self.pair(a, b)
        self.assertEqual(result.verdict, "UNDETERMINED")
        self.assertEqual(result.kind, "cross_jurisdiction")

    def test_unstated_applicability_is_undetermined(self):
        a = make_module("a", applies=None, escapes=[{"atom": "a1", "reason": "term_undefined"}])
        b = make_module("b", negated=True)
        self.assertEqual(self.pair(a, b).verdict, "UNDETERMINED")


class PrecedenceTests(unittest.TestCase):
    def test_explicit_exception_governs(self):
        right = make_module("right", relation="right", bearer="data_subject", excepts=["exception"])
        exception = make_module("exception", relation="privilege", negated=True)
        resolution = resolve(right, right.atoms[0], exception, exception.atoms[0])
        self.assertEqual(resolution.rule, "lex_specialis_exception")
        self.assertEqual(resolution.winner, "b", "the declared exception prevails, not the rule that cites it")

    def test_hierarchy(self):
        statute = make_module("statute", instrument="statute")
        regulation = make_module("regulation", instrument="regulation")
        self.assertEqual(resolve(statute, statute.atoms[0], regulation, regulation.atoms[0]).winner, "a")

    def test_specificity(self):
        general = make_module("general")
        specific = make_module("specific", conditions=["a", "b"])
        self.assertEqual(resolve(general, general.atoms[0], specific, specific.atoms[0]).winner, "b")

    def test_recency(self):
        old = make_module("old", valid_from="2018-05-25")
        new = make_module("new", valid_from="2024-01-01")
        self.assertEqual(resolve(old, old.atoms[0], new, new.atoms[0]).winner, "b")

    def test_no_rule_is_no_resolution(self):
        a = make_module("a")
        b = make_module("b")
        self.assertIsNone(resolve(a, a.atoms[0], b, b.atoms[0]))

    def test_cross_jurisdiction_is_never_resolved(self):
        a = make_module("a", jurisdiction="UK")
        b = make_module("b", jurisdiction="RU")
        self.assertIsNone(resolve(a, a.atoms[0], b, b.atoms[0]))


class StackReportTests(unittest.TestCase):
    def test_unresolved_conflict_caps_the_verdict(self):
        reg = registry([make_module("a"), make_module("b", negated=True), make_module("c")])
        report = compat.check_modules(reg, ["a", "b", "c"])
        self.assertEqual(report["verdict"], "CONFLICT")
        # a-vs-b and b-vs-c are contradictions; a-vs-c is a cumulative obligation and is not a finding
        self.assertEqual(report["counts"]["conflicts"], 2)

    def test_resolved_pair_lowers_severity_but_stays_visible(self):
        a = make_module("a", excepts=["b"])
        b = make_module("b", negated=True)
        reg = registry([a, b])
        report = compat.check_modules(reg, ["a", "b"])
        self.assertEqual(report["verdict"], "RESOLVED")
        self.assertEqual(report["findings"][0]["resolution"]["rule"], "lex_specialis_exception")

    def test_every_report_states_what_it_does_not_claim(self):
        reg = registry([make_module("a")])
        report = compat.check_modules(reg, ["a"])
        self.assertTrue(report["not_claimed"])
        self.assertTrue(all(nc["code"].startswith("NC-") for nc in report["not_claimed"]))


if __name__ == "__main__":
    unittest.main()
