"""Claims against a stack: the four verdicts and their boundaries."""

from __future__ import annotations

import unittest

from helpers import ROOT, make_module, registry

from nomos import claims
from nomos.stack import load_stack
from nomos.store import Registry

CLAIMS = ROOT / "evaluation" / "claims" / "uk-dp-core.json"


class ClaimFileTests(unittest.TestCase):
    def test_the_demonstration_file_loads(self):
        payload = claims.load_claims(CLAIMS)
        self.assertEqual(payload["schema"], "nomos.claims/1")
        self.assertEqual(len(payload["claims"]), 5)

    def test_a_bad_schema_is_refused(self):
        path = ROOT / "evaluation" / "claims" / "uk-dp-core.json"
        payload = claims.load_claims(path)
        payload["schema"] = "nope"
        import json
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            broken = Path(tmp) / "x.json"
            broken.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(ValueError):
                claims.load_claims(broken)


class VerdictTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()
        cls.stack = load_stack(ROOT / "stacks" / "uk-dp-core.stack.json")

    def run_claims(self, *rows):
        payload = {"schema": "nomos.claims/1", "claims": list(rows)}
        return claims.evaluate(self.registry, self.stack, payload)

    def test_a_supported_claim_has_evidence(self):
        report = self.run_claims({"id": "c", "actor": "data_subject", "action": "erase_personal_data", "relation": "right"})
        self.assertEqual(report["claims"][0]["verdict"], "SUPPORTED")
        self.assertTrue(report["claims"][0]["evidence"])

    def test_an_opposite_relation_contradicts(self):
        report = self.run_claims({"id": "c", "actor": "data_subject", "action": "erase_personal_data", "relation": "no_right"})
        self.assertEqual(report["claims"][0]["verdict"], "CONTRADICTED")

    def test_an_uncovered_action_is_not_mentioned(self):
        report = self.run_claims({"id": "c", "actor": "controller", "action": "sell_personal_data", "relation": "duty"})
        self.assertEqual(report["claims"][0]["verdict"], "NOT_MENTIONED")

    def test_a_related_but_different_relation_is_undetermined(self):
        report = self.run_claims({"id": "c", "actor": "controller", "action": "process_personal_data",
                                  "relation": "power"})
        self.assertEqual(report["claims"][0]["verdict"], "UNDETERMINED")

    def test_an_unstated_applicability_is_undetermined(self):
        module = make_module("unstated", applies=None, escapes=[{"atom": "a1", "reason": "unknown"}])
        reg = registry([module])
        payload = {"schema": "nomos.claims/1", "claims": [
            {"id": "c", "actor": "controller", "action": "process_personal_data", "relation": "duty"}]}
        report = claims.evaluate(reg, {"id": "s", "modules": ["unstated"]}, payload)
        self.assertEqual(report["claims"][0]["verdict"], "UNDETERMINED")

    def test_support_and_opposition_together_are_conflicted(self):
        left = make_module("duty", relation="duty")
        right = make_module("privilege", relation="privilege")
        reg = registry([left, right])
        payload = {"schema": "nomos.claims/1", "claims": [
            {"id": "c", "actor": "controller", "action": "process_personal_data", "relation": "duty"}]}
        report = claims.evaluate(reg, {"id": "s", "modules": ["duty", "privilege"]}, payload)
        self.assertEqual(report["claims"][0]["verdict"], "CONFLICTED")

    def test_the_boundary_is_stated(self):
        report = self.run_claims({"id": "c", "actor": "any", "action": "erase_personal_data", "relation": "right"})
        self.assertIn("NC-20", {nc["code"] for nc in report["not_claimed"]})

    def test_the_report_is_deterministic(self):
        first = self.run_claims({"id": "c", "actor": "data_subject", "action": "erase_personal_data", "relation": "right"})
        second = self.run_claims({"id": "c", "actor": "data_subject", "action": "erase_personal_data", "relation": "right"})
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
