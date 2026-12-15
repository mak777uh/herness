"""Applicability: forum, mandatory override, public policy, referral cycles."""

from __future__ import annotations

import unittest

from helpers import make_module, registry

from nomos import applicability, compat


def flag(module, name: str, value: bool = True):
    object.__setattr__(module.atoms[0], name, value)
    return module


class ChainTests(unittest.TestCase):
    def test_no_forum_means_no_chain(self):
        travelled = applicability.chain({})
        self.assertIsNone(travelled["forum"])
        self.assertEqual(travelled["path"], [])

    def test_a_linear_chain_has_a_terminal(self):
        origin = {"applying_forum": "UK", "referrals": {"UK": "RU", "RU": "CA"}}
        travelled = applicability.chain(origin)
        self.assertEqual(travelled["path"], ["UK", "RU", "CA"])
        self.assertEqual(travelled["terminal"], "CA")
        self.assertIsNone(travelled["cycle"])

    def test_a_cycle_is_detected(self):
        origin = {"applying_forum": "RU", "referrals": {"RU": "CA", "CA": "RU"}}
        travelled = applicability.chain(origin)
        self.assertEqual(travelled["cycle"], ["RU", "CA", "RU"])

    def test_a_renvoi_back_to_the_forum_is_a_cycle(self):
        origin = {"applying_forum": "UK", "referrals": {"UK": "RU", "RU": "UK"}}
        self.assertEqual(applicability.chain(origin)["cycle"], ["UK", "RU", "UK"])


class ResolveCrossTests(unittest.TestCase):
    def setUp(self):
        self.uk = make_module("uk", jurisdiction="UK", instrument="statute", negated=True)
        self.ru = make_module("ru", jurisdiction="RU", instrument="statute", relation="privilege")
        self.origin = {"policy": "mixed_declared", "applying_forum": "UK"}

    def test_without_a_forum_nothing_is_decided(self):
        self.assertIsNone(applicability.resolve_cross(self.uk, self.uk.atoms[0], self.ru, self.ru.atoms[0], {}))

    def test_a_mandatory_provision_displaces_the_foreign_norm(self):
        flag(self.uk, "mandatory")
        result = applicability.resolve_cross(self.uk, self.uk.atoms[0], self.ru, self.ru.atoms[0], self.origin)
        self.assertEqual(result["rule"], "override_mandatory")
        self.assertEqual(result["winner"], "a")

    def test_public_policy_blocks_the_foreign_result(self):
        flag(self.uk, "public_policy")
        result = applicability.resolve_cross(self.uk, self.uk.atoms[0], self.ru, self.ru.atoms[0], self.origin)
        self.assertEqual(result["rule"], "block_public_policy")
        self.assertIn("not applied", result["basis"])

    def test_a_pair_without_the_forum_is_not_decided_here(self):
        origin = {"applying_forum": "CA"}
        self.assertIsNone(applicability.resolve_cross(self.uk, self.uk.atoms[0], self.ru, self.ru.atoms[0], origin))

    def test_a_cycle_falls_back_to_the_forum_law(self):
        origin = {"applying_forum": "RU", "referrals": {"RU": "CA", "CA": "RU"}}
        result = applicability.resolve_cross(self.uk, self.uk.atoms[0], self.ru, self.ru.atoms[0], origin)
        self.assertEqual(result["rule"], "renvoi_cycle_fallback")
        self.assertEqual(result["winner"], "b")


class IntegrationTests(unittest.TestCase):
    def test_check_pair_reports_the_mandatory_override(self):
        uk = flag(make_module("uk", jurisdiction="UK", instrument="statute", negated=True), "mandatory")
        ru = make_module("ru", jurisdiction="RU", instrument="statute", relation="privilege")
        result = compat.check_pair(uk, uk.atoms[0], ru, ru.atoms[0],
                                   {"policy": "mixed_declared", "applying_forum": "UK"})
        self.assertEqual(result.verdict, "RESOLVED")
        self.assertEqual(result.kind, "override_mandatory")

    def test_without_a_forum_the_old_territory_rule_still_applies(self):
        uk = make_module("uk", jurisdiction="UK", instrument="statute", negated=True)
        ru = make_module("ru", jurisdiction="RU", instrument="statute", relation="privilege")
        result = compat.check_pair(uk, uk.atoms[0], ru, ru.atoms[0],
                                   {"policy": "mixed_declared", "precedence": ["UK", "RU"]})
        self.assertEqual(result.verdict, "RESOLVED")
        self.assertEqual(result.kind, "cross_jurisdiction")

    def test_the_report_counts_what_it_resolved(self):
        uk = flag(make_module("uk", jurisdiction="UK", instrument="statute", negated=True), "mandatory")
        ru = make_module("ru", jurisdiction="RU", instrument="statute", relation="privilege")
        report = applicability.report({"applying_forum": "UK"}, [uk, ru],
                                      [(uk, uk.atoms[0], ru, ru.atoms[0], "contradiction")])
        self.assertEqual(report["forum"], "UK")
        self.assertEqual(report["resolved"], 1)


if __name__ == "__main__":
    unittest.main()
