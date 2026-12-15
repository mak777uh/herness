"""Procedures close gaps only when they actually perform the duty."""

from __future__ import annotations

import json
import unittest

from helpers import ROOT, registry

from nomos import compat
from nomos.model import module_from_dict
from nomos.stack import load_stack
from nomos.store import Registry


class ProcedureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()

    def gap_codes(self, modules):
        return {g["code"] for g in compat.gap_analysis(self.registry, modules)}

    def test_a_duty_without_a_procedure_is_a_gap(self):
        module = self.registry.get("uk-gdpr-art-17-1")
        self.assertIn("C6_GAP_PROCEDURE", self.gap_codes([module]))

    def test_the_erasure_procedure_closes_the_gap(self):
        modules = [self.registry.get("uk-gdpr-art-17-1"), self.registry.get("model-erasure-procedure")]
        self.assertNotIn("C6_GAP_PROCEDURE", self.gap_codes(modules))

    def test_a_procedure_that_does_not_perform_the_duty_does_not_close_it(self):
        raw = json.loads((ROOT / "corpus" / "authored" / "model-erasure-procedure" / "erasure-procedure.json").read_text(encoding="utf-8"))
        raw["id"] = "wrong-procedure"
        raw["implements"] = ["uk-gdpr-art-17-1"]
        for atom in raw["atoms"]:
            atom["action"]["class"] = "unrelated_action"
        broken = module_from_dict(raw)
        reg = Registry(self.registry.modules + [broken], self.registry.sources)
        modules = [reg.get("uk-gdpr-art-17-1"), broken]
        codes = {g["code"] for g in compat.gap_analysis(reg, modules)}
        self.assertIn("C6_GAP_PROCEDURE", codes)

    def test_a_prohibition_without_a_sanction_is_a_gap(self):
        module = self.registry.get("model-no-sale")
        self.assertIn("C6_GAP_SANCTION", self.gap_codes([module]))

    def test_a_sanction_with_a_power_closes_the_gap(self):
        modules = [self.registry.get("model-no-sale"), self.registry.get("model-fine-sanction")]
        self.assertNotIn("C6_GAP_SANCTION", self.gap_codes(modules))

    def test_a_sanction_without_a_power_does_not_close_it(self):
        raw = json.loads((ROOT / "corpus" / "authored" / "model-fine-sanction" / "fine-sanction.json").read_text(encoding="utf-8"))
        raw["id"] = "toothless-sanction"
        for atom in raw["atoms"]:
            atom["relation"] = "duty"
            atom["action"]["negated"] = False
        toothless = module_from_dict(raw)
        reg = Registry(self.registry.modules + [toothless], self.registry.sources)
        codes = {g["code"] for g in compat.gap_analysis(reg, [reg.get("model-no-sale"), toothless])}
        self.assertIn("C6_GAP_SANCTION", codes)

    def test_the_erasure_stack_is_complete(self):
        raw = load_stack(ROOT / "stacks" / "erasure-complete.stack.json")
        modules = [self.registry.get(mid) for mid in raw["modules"]]
        report = compat.check_modules(self.registry, raw["modules"], raw.get("origin"))
        self.assertEqual(report["assembly"], "complete", report["gaps"])
        self.assertEqual(modules and compat.gap_analysis(self.registry, modules), [])

    def test_procedure_steps_do_not_require_their_own_procedure(self):
        modules = [self.registry.get("model-erasure-procedure")]
        self.assertEqual(compat.gap_analysis(self.registry, modules), [])


if __name__ == "__main__":
    unittest.main()
