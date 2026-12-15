"""Standards: recorded as procedures, never evaluated by the engine."""

from __future__ import annotations

import unittest

from helpers import anchor, make_module, registry

from nomos import cells, claims, compat
from nomos.model import module_from_dict
from nomos.store import load_schema, validate_module

STANDARD = {"id": "reasonable_efforts", "decision_maker": "court",
            "facts": ["cost", "risk", "sector"], "burden": "persuasion", "review": "appeal"}


def with_standard(module, standard=STANDARD):
    atom = module.atoms[0]
    object.__setattr__(atom, "standards", (dict(standard),))
    return module


class PairTests(unittest.TestCase):
    def test_a_pair_with_a_standard_is_undetermined(self):
        left = with_standard(make_module("a"))
        right = make_module("b", negated=True)
        result = compat.check_pair(left, left.atoms[0], right, right.atoms[0])
        self.assertEqual(result.verdict, "UNDETERMINED")
        self.assertEqual(result.kind, "standard_unresolved")

    def test_without_a_standard_the_same_pair_is_a_conflict(self):
        left = make_module("a")
        right = make_module("b", negated=True)
        result = compat.check_pair(left, left.atoms[0], right, right.atoms[0])
        self.assertEqual(result.verdict, "CONFLICT")

    def test_a_stack_report_states_the_boundary(self):
        report = compat.check_modules(registry([make_module("a")]))
        codes = {item["code"] for item in report["not_claimed"]}
        self.assertIn("NC-26", codes)


class ClaimTests(unittest.TestCase):
    def test_a_claim_about_a_standard_is_undetermined(self):
        module = with_standard(make_module("m"))
        payload = {"schema": "nomos.claims/1", "claims": [
            {"id": "c", "actor": "controller", "action": "process_personal_data", "relation": "duty"}]}
        report = claims.evaluate(registry([module]), {"id": "s", "modules": ["m"]}, payload)
        self.assertEqual(report["claims"][0]["verdict"], "UNDETERMINED")
        self.assertIn("standard", report["claims"][0]["reason"])


class CellTests(unittest.TestCase):
    def test_a_cell_with_a_standard_is_counted(self):
        module = with_standard(make_module("m"))
        report = cells.report(registry([module]))
        self.assertEqual(report["counts"]["with_standards"], 1)

    def test_a_cell_without_a_standard_is_not_counted(self):
        report = cells.report(registry([make_module("m")]))
        self.assertEqual(report["counts"]["with_standards"], 0)


class SchemaTests(unittest.TestCase):
    def test_a_standard_needs_a_decision_maker(self):
        raw = _raw_module()
        raw["atoms"][0]["standards"] = [{"id": "reasonable_efforts"}]
        findings = validate_module(module_from_dict(raw), load_schema("module.schema.json"))
        self.assertIn("C1_SCHEMA_INVALID", {f["code"] for f in findings})

    def test_a_complete_standard_validates(self):
        raw = _raw_module()
        raw["atoms"][0]["standards"] = [dict(STANDARD)]
        findings = validate_module(module_from_dict(raw), load_schema("module.schema.json"))
        self.assertEqual(findings, [])


def _raw_module() -> dict:
    return {
        "schema": "nomos.module/1",
        "id": "test-mod",
        "title": "m",
        "jurisdiction": "UK",
        "source": "src",
        "locator": "Art. 1",
        "instrument": "statute",
        "status": "in_force",
        "valid_from": "2020-01-01",
        "valid_to": None,
        "terms": [],
        "atoms": [
            {
                "id": "a1",
                "relation": "duty",
                "bearer": "controller",
                "counterparty": "data_subject",
                "action": {"verb": "process", "object": "personal_data", "class": "process_personal_data", "negated": False},
                "conditions": [],
                "applies": True,
                "anchor": anchor(),
            }
        ],
        "escapes": [],
        "conflicts_policy": {"default": "refuse"},
        "extraction": {"method": "manual", "by": "tests", "date": "2026-11-02"},
    }


if __name__ == "__main__":
    unittest.main()


