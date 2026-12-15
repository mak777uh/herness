"""Territory dossiers."""

from __future__ import annotations

import unittest

from helpers import ROOT

from nomos import report
from nomos.stack import load_stack
from nomos.store import Registry


class DossierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()
        cls.stack = load_stack(ROOT / "stacks" / "rights-demo.stack.json")
        cls.dossier = report.build(cls.stack, cls.registry)

    def test_identity_is_pinned_to_a_registry_digest(self):
        self.assertEqual(self.dossier["registry_digest"], self.registry.digest)
        self.assertEqual(len(self.dossier["lock_digest"]), 64)

    def test_modules_are_listed_with_rating_and_source_strength(self):
        self.assertEqual(len(self.dossier["modules"]), len(self.stack["modules"]))
        for row in self.dossier["modules"]:
            self.assertIn("rating", row)
            self.assertIn(row["source_kind"], ("official", "official-mirror", "consolidated", "secondary", "authored"))

    def test_competition_is_included_and_exclusions_are_visible(self):
        self.assertIn("access_personal_data", self.dossier["competition"])
        self.assertTrue(self.dossier["excluded_candidates"])
        self.assertTrue(any(row["candidate"] == "ca-pipeda-9-1" for row in self.dossier["excluded_candidates"]))

    def test_render_is_deterministic(self):
        first = report.render(self.dossier)
        second = report.render(report.build(self.stack, self.registry))
        self.assertEqual(first, second)

    def test_render_contains_every_section_and_boundary(self):
        text = report.render(self.dossier)
        for heading in ("## Identity", "## Adopted modules", "## Verdict", "## Gaps", "## Competition", "## What this does not claim"):
            self.assertIn(heading, text)
        self.assertIn("NC-01", text)
        self.assertIn("not legal advice", text)

    def test_dossier_without_competition_is_still_complete(self):
        dossier = report.build(self.stack, self.registry, with_competition=False)
        text = report.render(dossier)
        self.assertIn("No alternative module covers the slots", text)


if __name__ == "__main__":
    unittest.main()
