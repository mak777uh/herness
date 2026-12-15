"""The docs check must be able to fail, and the status must not lie."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from helpers import ROOT

from nomos import docs, status
from nomos.store import Registry


class DocsTests(unittest.TestCase):
    def test_the_repository_is_clean(self):
        self.assertEqual(docs.check(), [])

    def test_a_stale_module_count_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text(
                "Status: **v1.12, working prototype.** 999 modules and 252 tests.\n", encoding="utf-8")
            codes = {f["code"] for f in docs.check(root)}
            self.assertIn("D1_STALE_NUMBER", codes)

    def test_a_stale_version_word_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("Status: v0.1, working prototype.\n", encoding="utf-8")
            codes = {f["code"] for f in docs.check(root)}
            self.assertIn("D2_STALE_VERSION", codes)

    def test_a_roadmap_row_for_implemented_work_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            (root / "docs" / "roadmap.md").write_text("| `legalruleml-core` | planned |\n", encoding="utf-8")
            codes = {f["code"] for f in docs.check(root)}
            self.assertIn("D3_ROADMAP_DONE", codes)

    def test_the_status_block_is_the_only_number_source(self):
        text = "Status: 37 modules and 252 tests.\n\n* UK - 11 modules\n"
        self.assertIn("37 modules", docs.status_block(text))
        self.assertNotIn("11 modules", docs.status_block(text))


class StatusTests(unittest.TestCase):
    def test_the_snapshot_matches_the_registry(self):
        registry = Registry.load()
        payload = status.snapshot(registry)
        self.assertEqual(payload["modules"], len(registry.modules))
        self.assertEqual(payload["atoms"], sum(len(m.atoms) for m in registry.modules))
        self.assertTrue(payload["registry_current"])
        self.assertEqual(payload["validation_findings"], 0)

    def test_the_snapshot_has_the_expected_shape(self):
        payload = status.snapshot()
        for key in ("modules", "atoms", "sources", "cells", "library", "registry_current"):
            self.assertIn(key, payload)
        self.assertIn("archetypes", payload["cells"])
        self.assertIn("queue", payload["library"])


if __name__ == "__main__":
    unittest.main()
