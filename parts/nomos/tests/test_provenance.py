"""Provenance: every artifact has an activity and an agent."""

from __future__ import annotations

import unittest
from types import SimpleNamespace

from helpers import make_module, registry

from nomos import provenance
from nomos.store import Registry


class ProvenanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = Registry.load()

    def test_every_module_is_an_entity_and_every_activity_generates_it(self):
        payload = provenance.graph(self.registry)
        self.assertEqual(payload["counts"]["modules"], len(self.registry.modules))
        digests = {e["id"] for e in payload["entities"] if e.get("subtype") == "module"}
        generated = {a["generated"] for a in payload["activities"]}
        self.assertEqual(digests, generated)

    def test_sources_are_entities_too(self):
        payload = provenance.graph(self.registry)
        source_ids = {e["id"] for e in payload["entities"] if e.get("subtype") is None}
        self.assertEqual(source_ids, set(self.registry.sources))

    def test_the_corpus_is_clean(self):
        self.assertEqual(provenance.check(self.registry), [])

    def test_an_anonymous_module_is_refused(self):
        module = make_module("anon")
        object.__setattr__(module, "extraction", {"method": "manual", "by": "", "date": "2026-11-01"})
        findings = provenance.check(Registry([module], {}))
        self.assertIn("P1_PROV_AGENT_MISSING", {f["code"] for f in findings})

    def test_an_undated_module_is_flagged(self):
        module = make_module("undated")
        object.__setattr__(module, "extraction", {"method": "manual", "by": "tests", "date": ""})
        findings = provenance.check(Registry([module], {}))
        self.assertIn("P1_PROV_DATE_MISSING", {f["code"] for f in findings})

    def test_a_malformed_external_identifier_is_refused(self):
        module = make_module("bad-eli")
        object.__setattr__(module, "eli", "not a uri")
        findings = provenance.check(Registry([module], {}))
        self.assertIn("P1_ELI_MALFORMED", {f["code"] for f in findings})

    def test_an_unpinned_source_is_refused(self):
        module = make_module("m")
        source = SimpleNamespace(id="s", url=None, licence=None, kind="official", retrieved_at=None, text_sha256=None)
        findings = provenance.check(Registry([module], {"s": source}))
        self.assertIn("P1_SOURCE_UNPINNED", {f["code"] for f in findings})

    def test_the_graph_is_deterministic(self):
        first = provenance.graph(self.registry)
        second = provenance.graph(self.registry)
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
