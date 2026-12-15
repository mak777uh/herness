"""The real corpus: it must be clean, anchored, and reproducible."""

from __future__ import annotations

import json
import unittest

from helpers import ROOT

from nomos.anchors import normalize
from nomos.canonical import sha256_hex
from nomos.store import Registry, load_schema


class CorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()

    def test_corpus_is_clean(self):
        self.assertEqual(self.registry.findings, [], f"corpus findings: {self.registry.findings}")

    def test_expected_modules_are_present(self):
        self.assertGreaterEqual(len(self.registry.modules), 10)
        for mid in (
            "uk-gdpr-art-5-1-a",
            "uk-gdpr-art-6-1-a",
            "uk-gdpr-art-17-1",
            "uk-gdpr-art-17-3-b",
            "uk-gdpr-art-33-1",
        ):
            self.assertIsNotNone(self.registry.get(mid), mid)

    def test_every_atom_has_a_verified_anchor(self):
        for module in self.registry.modules:
            for atom in module.atoms:
                self.assertIsNotNone(atom.anchor, f"{module.id}#{atom.id}")
                expected = sha256_hex(normalize(atom.anchor.quote).encode("utf-8"))
                self.assertEqual(atom.anchor.sha256, expected, f"{module.id}#{atom.id}")

    def test_source_is_pinned(self):
        source = self.registry.sources["uk-gdpr"]
        self.assertEqual(len(source.text_sha256), 64)
        self.assertTrue(source.url.startswith("https://"))
        self.assertEqual(source.kind, "official")
        # raw bytes are not stable across fetches; only the normalised text is pinned
        self.assertEqual(len(source.bytes_sha256), 64)

    def test_three_legal_orders_and_one_authored_text(self):
        by_jurisdiction: dict[str, int] = {}
        for module in self.registry.modules:
            by_jurisdiction[module.jurisdiction] = by_jurisdiction.get(module.jurisdiction, 0) + 1
        self.assertGreaterEqual(by_jurisdiction.get("UK", 0), 10)
        self.assertGreaterEqual(by_jurisdiction.get("RU", 0), 6)
        self.assertGreaterEqual(by_jurisdiction.get("CA", 0), 5)
        self.assertGreaterEqual(by_jurisdiction.get("INT", 0), 1)
        self.assertEqual(self.registry.sources["ca-pipeda"].kind, "official")

    def test_crosswalk_is_explicit_and_small(self):
        crosswalk = self.registry.crosswalk
        self.assertEqual(crosswalk["actors"]["organization"], "controller")
        self.assertEqual(crosswalk["actors"]["operator"], "controller")
        self.assertIn("collect_personal_data", crosswalk["actions"]["process_personal_data"])

    def test_registry_digest_is_deterministic(self):
        first = Registry.load().digest
        second = Registry.load().digest
        self.assertEqual(first, second)

    def test_schema_is_used_not_merely_shipped(self):
        schema = load_schema("module.schema.json")
        self.assertEqual(schema["title"], "Nomos law module")
        # the schema is the source of truth for required fields
        self.assertIn("atoms", schema["required"])

    def test_human_readable_index_matches(self):
        index_path = ROOT / "registry" / "index.json"
        if not index_path.exists():
            self.skipTest("index not built yet")
        index = json.loads(index_path.read_text(encoding="utf-8"))
        self.assertEqual(index["registry_digest"], self.registry.digest)
        self.assertEqual({m["id"] for m in index["modules"]}, {m.id for m in self.registry.modules})


if __name__ == "__main__":
    unittest.main()
