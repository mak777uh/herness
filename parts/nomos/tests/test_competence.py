"""Competence: authorized, unauthorized, undetermined."""

from __future__ import annotations

import unittest

from helpers import make_module, registry

from nomos import competence, compat

AUTHORITIES = {
    "parliament": {
        "id": "parliament", "kind": "legislature", "basis": "constitution",
        "jurisdiction": "UK", "instruments": ["statute", "regulation"], "domains": ["*"],
    },
    "regulator": {
        "id": "regulator", "kind": "regulator", "basis": "delegation",
        "jurisdiction": "UK", "instruments": ["guidance"], "domains": ["data-protection"],
    },
}


def with_authority(module, authority, basis="constitution"):
    object.__setattr__(module, "enacting_authority", authority)
    object.__setattr__(module, "competence_basis", basis)
    return module


class EvaluateTests(unittest.TestCase):
    def test_an_authority_with_the_instrument_is_authorized(self):
        module = with_authority(make_module("m"), "parliament")
        row = competence.evaluate_module(module, AUTHORITIES)
        self.assertEqual(row["verdict"], "authorized")

    def test_an_instrument_outside_the_competence_is_unauthorized(self):
        module = with_authority(make_module("m", instrument="statute"), "regulator")
        row = competence.evaluate_module(module, AUTHORITIES)
        self.assertEqual(row["verdict"], "unauthorized")
        self.assertIn("guidance", row["reason"])

    def test_a_foreign_jurisdiction_is_unauthorized(self):
        module = with_authority(make_module("m", jurisdiction="RU"), "parliament")
        row = competence.evaluate_module(module, AUTHORITIES)
        self.assertEqual(row["verdict"], "unauthorized")

    def test_an_unknown_authority_is_undetermined(self):
        module = with_authority(make_module("m"), "ghost")
        row = competence.evaluate_module(module, AUTHORITIES)
        self.assertEqual(row["verdict"], "undetermined")
        self.assertIn("not in the register", row["reason"])

    def test_a_module_without_an_authority_is_undetermined(self):
        row = competence.evaluate_module(make_module("m"), AUTHORITIES)
        self.assertEqual(row["verdict"], "undetermined")
        self.assertIn("no enacting authority", row["reason"])

    def test_a_real_authority_with_the_instrument_is_authorized(self):
        report = competence.evaluate(registry([with_authority(make_module("m"), "uk-parliament")]))
        self.assertEqual(report["counts"]["authorized"], 1)

    def test_findings_use_the_catalogue(self):
        report = competence.evaluate(registry([with_authority(make_module("m"), "ghost")]))
        codes = {f["code"] for f in competence.findings(report)}
        self.assertEqual(codes, {"C8_COMPETENCE_UNDETERMINED"})


class ReportTests(unittest.TestCase):
    def test_a_stack_report_carries_competence(self):
        module = with_authority(make_module("m"), "uk-parliament")
        reg = registry([module])
        report = compat.check_modules(reg, ["m"])
        self.assertIn("competence", report)
        self.assertEqual(report["competence"]["counts"]["authorized"], 1)

    def test_a_regulator_cannot_enact_a_statute_in_a_stack(self):
        module = with_authority(make_module("m", instrument="statute"), "uk-ico")
        reg = registry([module])
        report = compat.check_modules(reg, ["m"])
        self.assertEqual(report["competence"]["counts"]["unauthorized"], 1)
        self.assertEqual(len(report["competence"]["problems"]), 1)


if __name__ == "__main__":
    unittest.main()
