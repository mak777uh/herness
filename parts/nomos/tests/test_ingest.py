"""Ingestion: proposals are queued, decisions are recorded, the corpus is untouched."""

from __future__ import annotations

import unittest

from helpers import ROOT

from nomos import ingest

EN_TEXT = (
    "Article 7. The controller shall inform the data subject without undue delay. "
    "The controller shall not use the data for another purpose. "
    "The data subject may request erasure at any time."
)

RU_TEXT = (
    "Статья 9. Оператор обязан уведомить субъекта в течение трёх дней. "
    "Оператор не вправе использовать данные для иных целей. "
    "Субъект вправе требовать уточнения данных."
)


class ProposalTests(unittest.TestCase):
    def test_english_markers_produce_three_candidates(self):
        proposals = ingest.propose(EN_TEXT, lang="en")
        forces = sorted(p.force for p in proposals)
        self.assertEqual(forces, ["duty", "privilege", "prohibition"])

    def test_russian_markers_produce_three_candidates(self):
        proposals = ingest.propose(RU_TEXT, lang="ru")
        forces = sorted(p.force for p in proposals)
        self.assertEqual(forces, ["duty", "privilege", "prohibition"])

    def test_quotes_are_exact_spans_of_the_normalised_text(self):
        normalised = __import__("nomos.anchors", fromlist=["normalize"]).normalize(EN_TEXT)
        for proposal in ingest.propose(EN_TEXT, lang="en"):
            self.assertEqual(normalised[proposal.start:proposal.end], proposal.quote)

    def test_locator_is_carried_from_the_text(self):
        proposals = ingest.propose(EN_TEXT, lang="en")
        self.assertTrue(all(p.locator == "Article 7" for p in proposals))

    def test_proposals_are_deterministic(self):
        self.assertEqual([p.as_dict() for p in ingest.propose(EN_TEXT)], [p.as_dict() for p in ingest.propose(EN_TEXT)])

    def test_metadata_preamble_is_not_proposed(self):
        xml = (
            "<Legislation><Metadata><p>Public General Act, shall, may, must, "
            "http://example.invalid/authority/language/ENG ENG language English</p></Metadata>"
            "<Body><p>Article 16. The data subject shall have the right to obtain rectification.</p></Body></Legislation>"
        )
        proposals = ingest.propose(xml, lang="en")
        self.assertEqual(len(proposals), 1)
        self.assertIn("rectification", proposals[0].quote)
        self.assertEqual(proposals[0].locator, "Article 16")

    def test_no_actor_or_action_is_invented(self):
        for proposal in ingest.propose(EN_TEXT):
            payload = proposal.as_dict()
            self.assertNotIn("actor", payload)
            self.assertNotIn("action", payload)
            self.assertEqual(payload["status"], "proposed")


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.queue = ingest.build_queue("demo", EN_TEXT, lang="en")

    def test_queue_is_content_addressed(self):
        receipt = ingest.build_receipt(self.queue, source_bytes=len(EN_TEXT.encode()), seconds=0.12)
        self.assertEqual(receipt["candidates"], 3)
        self.assertEqual(len(receipt["queue_digest"]), 64)
        self.assertEqual(receipt["text_sha256"], self.queue["text_sha256"])

    def test_decision_changes_only_the_queue(self):
        candidate = self.queue["candidates"][0]["id"]
        decided = ingest.decide(self.queue, candidate, "accepted", "reviewer-1", "checked against the source")
        self.assertEqual(ingest.pending(decided), ingest.pending(self.queue)[1:])
        statuses = {c["id"]: c["status"] for c in decided["candidates"]}
        self.assertEqual(statuses[candidate], "accepted")

    def test_unknown_candidate_is_refused(self):
        with self.assertRaises(KeyError):
            ingest.decide(self.queue, "deadbeef", "accepted", "reviewer-1")

    def test_invalid_decision_is_refused(self):
        with self.assertRaises(ValueError):
            ingest.decide(self.queue, self.queue["candidates"][0]["id"], "maybe", "reviewer-1")

    def test_summary_counts(self):
        text = ingest.summarise(self.queue)
        self.assertIn("proposed 3", text)


if __name__ == "__main__":
    unittest.main()
