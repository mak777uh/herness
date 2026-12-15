"""The source library: generated registry, ordered queue, closed statuses."""

from __future__ import annotations

import json
import unittest

from helpers import ROOT

from nomos import library
from nomos.store import Registry


class LibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = library.load_sources()

    def test_every_entry_has_a_claim_and_a_url(self):
        self.assertGreaterEqual(len(self.sources), 20)
        for entry in self.sources:
            self.assertTrue(entry["claim"], entry["id"])
            self.assertTrue(entry["url"].startswith("http"), entry["id"])

    def test_library_is_clean(self):
        findings = library.validate(self.sources)
        self.assertEqual(findings, [], findings)

    def test_registry_and_queue_are_current(self):
        self.assertEqual(library.check(), [])

    def test_queue_order_is_core_partial_first(self):
        items = library.queue(self.sources)["items"]
        keys = [(library._RELEVANCE_RANK[i["relevance"]], library._STATUS_RANK[i["status"]]) for i in items]
        self.assertEqual(keys, sorted(keys))
        for item in items:
            self.assertIn(item["status"], ("partial", "unread"))
            self.assertNotEqual(item["relevance"], "rejected")

    def test_read_entries_name_their_adoption_paths(self):
        for entry in self.sources:
            if entry["status"] != "read":
                continue
            self.assertTrue(entry.get("read_note"), entry["id"])
            for path in entry.get("adopted_in", []):
                self.assertTrue((ROOT / path).exists(), f"{entry['id']} -> {path}")

    def test_duplicate_and_missing_fields_are_refused(self):
        broken = [{"id": "x", "title": "X"}]
        codes = {f["code"] for f in library.validate(broken)}
        self.assertIn("L2_MISSING_FIELD", codes)
        dup = [dict(self.sources[0]), dict(self.sources[0])]
        codes = {f["code"] for f in library.validate(dup)}
        self.assertIn("L1_DUPLICATE_ID", codes)

    def test_registry_mentions_adoptions(self):
        text = library.registry(self.sources)
        self.assertIn("## Adopted", text)
        self.assertIn("permission_strength", text)
        self.assertIn("src/nomos/compat.py", text)

    def test_questions_group_the_tagged_sources(self):
        grouped = library.questions(self.sources)
        self.assertIn("Q2", grouped)
        self.assertGreaterEqual(grouped["Q2"]["sources"], 3)
        self.assertEqual(list(grouped), sorted(grouped))

    def test_untagged_sources_are_not_counted(self):
        grouped = library.questions([{"id": "x", "decision": "pending"}])
        self.assertEqual(grouped, {})

    def test_queue_is_deterministic(self):
        first = json.dumps(library.queue(self.sources), sort_keys=True)
        second = json.dumps(library.queue(self.sources), sort_keys=True)
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
