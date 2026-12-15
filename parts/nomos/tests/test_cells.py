"""Cells: signatures, archetypes and variants."""

from __future__ import annotations

import unittest

from helpers import make_module, registry

from nomos import cells
from nomos.store import Registry


class CellTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()
        cls.report = cells.report(cls.registry)

    def test_the_corpus_produces_cells(self):
        self.assertGreater(self.report["counts"]["cells"], 0)
        self.assertGreater(self.report["counts"]["archetypes"], 0)

    def test_a_cell_seen_in_two_orders_is_an_archetype(self):
        first = make_module("a", jurisdiction="UK")
        second = make_module("b", jurisdiction="RU")
        report = cells.report(registry([first, second]))
        self.assertEqual(report["counts"]["archetypes"], 1)
        self.assertEqual(report["cells"][0]["kind"], "archetype")

    def test_a_cell_seen_once_is_a_candidate(self):
        module = make_module("a", jurisdiction="UK")
        report = cells.report(registry([module]))
        self.assertEqual(report["cells"][0]["kind"], "candidate")

    def test_conditions_are_variants_not_new_cells(self):
        first = make_module("a", jurisdiction="UK", conditions=["consent_given"])
        second = make_module("b", jurisdiction="RU", conditions=["contract_needed"])
        report = cells.report(registry([first, second]))
        self.assertEqual(report["counts"]["cells"], 1)
        self.assertEqual(len(report["cells"][0]["variants"]), 2)

    def test_a_different_counterparty_is_a_different_cell(self):
        left = make_module("a", counterparty="controller")
        right = make_module("b", counterparty="processor")
        report = cells.report(registry([left, right]))
        self.assertEqual(report["counts"]["cells"], 2)

    def test_the_signature_names_the_counterparty(self):
        report = cells.report(registry([make_module("a", counterparty="controller")]))
        self.assertEqual(report["cells"][0]["cell"]["counterparty"], "controller")

    def test_a_right_and_its_duty_are_one_cell_in_the_correlative_view(self):
        right = make_module("right", relation="right", jurisdiction="UK", bearer="data_subject", counterparty="controller")
        duty = make_module("duty", relation="duty", jurisdiction="RU", bearer="controller", counterparty="data_subject")
        strict = cells.report(registry([right, duty]))
        correlative = cells.report(registry([right, duty]), correlative=True)
        self.assertEqual(strict["counts"]["cells"], 2)
        self.assertEqual(correlative["counts"]["cells"], 1)
        self.assertEqual(correlative["counts"]["archetypes"], 1)

    def test_the_core_is_archetypes_only(self):
        core = cells.core(self.report)
        self.assertTrue(all(cell["kind"] == "archetype" for cell in core))

    def test_powers_are_cells_too(self):
        module = make_module("p", relation="power")
        report = cells.report(registry([module]))
        self.assertEqual(report["cells"][0]["cell"]["force"], "NONE")

    def test_the_report_states_its_boundary(self):
        codes = {nc["code"] for nc in self.report["not_claimed"]}
        self.assertIn("NC-23", codes)
        self.assertIn("NC-24", codes)
        self.assertIn("NC-25", codes)

    def test_the_report_is_deterministic(self):
        self.assertEqual(cells.report(self.registry), cells.report(self.registry))


if __name__ == "__main__":
    unittest.main()

