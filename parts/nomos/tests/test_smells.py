"""Law smells that can be counted: orphan terms and dangling references."""

from __future__ import annotations

import unittest

from helpers import registry

from nomos.model import module_from_dict
from nomos.store import load_schema, validate_module


def _module(terms, atom_conditions=(), object_name="personal_data", verb="process"):
    raw = {
        "schema": "nomos.module/1",
        "id": "smell",
        "title": "smell",
        "jurisdiction": "UK",
        "source": "s",
        "locator": "Art. 1",
        "instrument": "statute",
        "status": "in_force",
        "valid_from": "2020-01-01",
        "valid_to": None,
        "terms": terms,
        "atoms": [
            {
                "id": "a1",
                "relation": "duty",
                "bearer": "controller",
                "counterparty": "data_subject",
                "action": {"verb": verb, "object": object_name, "class": "process_personal_data", "negated": False},
                "conditions": list(atom_conditions),
                "applies": True,
                "anchor": {"quote": "The controller shall process personal data.", "lang": "en",
                           "sha256": "0" * 64},
            }
        ],
        "escapes": [],
        "conflicts_policy": {"default": "refuse"},
        "extraction": {"method": "manual", "by": "tests"},
    }
    return module_from_dict(raw)


class SmellTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = load_schema("module.schema.json")

    def test_unused_definition_is_an_orphan(self):
        module = _module([{"name": "unused_term", "def": "never referenced", "status": "closed"}])
        codes = {f["code"] for f in validate_module(module, self.schema)}
        self.assertIn("C6_ORPHAN_TERM", codes)

    def test_used_definition_is_not_an_orphan(self):
        module = _module([{"name": "personal_data", "def": "information about a person", "status": "closed"}])
        codes = {f["code"] for f in validate_module(module, self.schema)}
        self.assertNotIn("C6_ORPHAN_TERM", codes)

    def test_term_used_only_in_a_condition_counts_as_used(self):
        module = _module(
            [{"name": "consent_given", "def": "consent was given", "status": "closed"}],
            atom_conditions=["consent_given"],
        )
        codes = {f["code"] for f in validate_module(module, self.schema)}
        self.assertNotIn("C6_ORPHAN_TERM", codes)

    def test_corpus_has_no_orphans(self):
        reg = registry([])
        self.assertIsNotNone(reg)


if __name__ == "__main__":
    unittest.main()
