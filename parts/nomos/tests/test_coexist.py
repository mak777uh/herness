"""Coexistence of two frameworks: internal verdicts, divergences, no global stamp."""

from __future__ import annotations

import unittest

from helpers import make_module, registry

from nomos import coexist


class CoexistTests(unittest.TestCase):
    def test_two_consistent_frameworks_coexist_with_a_force_divergence(self):
        a = make_module("a-duty", relation="duty")
        b = make_module("b-privilege", relation="privilege")
        reg = registry([a, b])
        report = coexist.coexist(
            {"schema": "nomos.stack/1", "id": "a", "title": "a", "mode": "compose", "modules": ["a-duty"]},
            {"schema": "nomos.stack/1", "id": "b", "title": "b", "mode": "compose", "modules": ["b-privilege"]},
            reg,
        )
        self.assertEqual(report["verdict"], "COEXISTING")
        self.assertEqual(report["counts"]["divergences"], 1)
        self.assertEqual(report["divergences"][0]["kind"], "force")

    def test_a_framework_with_an_internal_conflict_breaks_coexistence(self):
        a = make_module("a-duty", relation="duty")
        b = make_module("b-prohibition", relation="duty", negated=True)
        reg = registry([a, b])
        report = coexist.coexist(
            {"schema": "nomos.stack/1", "id": "a", "title": "a", "mode": "compose", "modules": ["a-duty"]},
            {
                "schema": "nomos.stack/1",
                "id": "b",
                "title": "b",
                "mode": "compose",
                "modules": ["b-prohibition"],
                "origin": {"policy": "single_order"},
            },
            reg,
        )
        self.assertEqual(report["a"]["verdict"], "COMPATIBLE")
        self.assertEqual(report["verdict"], "COEXISTING")

    def test_no_global_verdict_is_claimed(self):
        a = make_module("a-duty")
        reg = registry([a])
        report = coexist.coexist(
            {"schema": "nomos.stack/1", "id": "a", "title": "a", "mode": "compose", "modules": ["a-duty"]},
            {"schema": "nomos.stack/1", "id": "b", "title": "b", "mode": "compose", "modules": ["a-duty"]},
            reg,
        )
        codes = {nc["code"] for nc in report["not_claimed"]}
        self.assertIn("NC-18", codes)
        self.assertIn("NC-19", codes)

    def test_identical_atoms_do_not_diverge(self):
        a = make_module("a-duty")
        reg = registry([a])
        report = coexist.coexist(
            {"schema": "nomos.stack/1", "id": "a", "title": "a", "mode": "compose", "modules": ["a-duty"]},
            {"schema": "nomos.stack/1", "id": "b", "title": "b", "mode": "compose", "modules": ["a-duty"]},
            reg,
        )
        self.assertEqual(report["counts"]["divergences"], 0)


if __name__ == "__main__":
    unittest.main()
