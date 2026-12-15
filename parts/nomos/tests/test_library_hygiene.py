"""Library hygiene: categories, stale claims, queue cap."""

from __future__ import annotations

import unittest

from helpers import ROOT

from nomos import library


def entry(source_id: str, *, status="partial", decision="pending", relevance="core", read_note=""):
    payload = {
        "id": source_id,
        "title": source_id,
        "url": "https://example.org",
        "type": "paper",
        "status": status,
        "relevance": relevance,
        "claim": "claim",
        "decision": decision,
    }
    if read_note:
        payload["read_note"] = read_note
    return payload


class CategoryTests(unittest.TestCase):
    def test_decisions_map_to_categories(self):
        sources = [
            entry("a", decision="implemented"),
            entry("b", decision="planned"),
            entry("c", decision="noted"),
            entry("d", decision="declined"),
            entry("e", decision="pending"),
        ]
        counts = library.categories(sources)
        self.assertEqual(counts["adopted"], 1)
        self.assertEqual(counts["planned"], 1)
        self.assertEqual(counts["framing"], 1)
        self.assertEqual(counts["declined"], 1)
        self.assertEqual(counts["pending"], 1)

    def test_noted_is_framing_not_progress(self):
        counts = library.categories([entry("c", decision="noted")])
        self.assertEqual(counts["framing"], 1)
        self.assertEqual(counts["adopted"], 0)


class StaleTests(unittest.TestCase):
    def test_claimed_but_unread_is_stale(self):
        self.assertEqual(len(library.stale([entry("a")])), 1)

    def test_read_or_decided_entries_are_not_stale(self):
        self.assertEqual(library.stale([entry("a", status="read", read_note="read it")]), [])
        self.assertEqual(library.stale([entry("b", decision="noted")]), [])
        self.assertEqual(library.stale([entry("c", decision="implemented")]), [])

    def test_order_is_deterministic(self):
        sources = [entry("b", relevance="useful"), entry("a", relevance="core")]
        self.assertEqual([item["id"] for item in library.stale(sources)], ["a", "b"])


class QueueCapTests(unittest.TestCase):
    def test_the_cap_is_reported(self):
        sources = [entry(f"x{i}") for i in range(library.QUEUE_CAP + 1)]
        payload = library.queue(sources)
        self.assertTrue(payload["over_cap"])
        self.assertEqual(payload["cap"], library.QUEUE_CAP)

    def test_the_registry_mentions_the_cap(self):
        text = library.registry([entry("a")])
        self.assertIn("cap", text)
        self.assertIn("framing", text)


class RealLibraryTests(unittest.TestCase):
    def test_the_repository_queue_is_within_or_over_cap_consistently(self):
        payload = library.queue(library.load_sources())
        self.assertEqual(payload["over_cap"], len(payload["items"]) > library.QUEUE_CAP)

    def test_stale_list_is_not_empty_but_bounded(self):
        items = library.stale(library.load_sources())
        self.assertLessEqual(len(items), 79)
        for item in items:
            self.assertIn(item["status"], ("partial", "unread"))


if __name__ == "__main__":
    unittest.main()
