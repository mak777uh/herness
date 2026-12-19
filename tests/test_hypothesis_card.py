"""Tests for pure OOA-001 hypothesis-card helper (herness.hypothesis-card.v1)."""
from __future__ import annotations
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from core import hypothesis_card as hc


def card(**over):
    base = dict(id="H-HER-1", intent="intent checkable predicate", hypothesis="if card then fewer false PASS",
                falsifier="no reduction after prereg window", baseline="historical PARTIAL rate",
                witness="10 research tasks with limitations field", non_claims=("cannot prove research value",),
                prereg_at="2026-12-20T00:00:00Z", task_id="T-920")
    base.update(over)
    return hc.HypothesisCard(**base)


class TestHypothesisCard(unittest.TestCase):
    def test_valid_roundtrip(self):
        c = card(); d = c.to_dict()
        self.assertEqual(d["schema"], hc.SCHEMA)
        self.assertEqual(d["non_claims"], ["cannot prove research value"])
        self.assertEqual(hc.HypothesisCard.from_dict(d), c)
        self.assertEqual(hc.validate_card_dict(d), d)

    def test_missing_fields_and_non_claims_fail_closed(self):
        for field_name in ("id", "intent", "hypothesis", "falsifier", "baseline", "witness", "prereg_at"):
            with self.assertRaises(hc.HypothesisError):
                card(**{field_name: "   "}).to_dict()
        with self.assertRaises(hc.HypothesisError):
            card(non_claims=()).to_dict()
        with self.assertRaises(hc.HypothesisError):
            card(non_claims=("ok", "")).to_dict()

    def test_bad_schema_rejected(self):
        d = card().to_dict(); d["schema"] = "wrong"
        with self.assertRaises(hc.HypothesisError): hc.HypothesisCard.from_dict(d)
        with self.assertRaises(hc.HypothesisError): hc.HypothesisCard.from_dict([])

    def test_result_check_requires_falsifier_and_verdict(self):
        c = card()
        self.assertEqual(hc.check_result_against_card(c, {}), ["result.verdict missing or not a known verdict",
            "result.falsifier_hit must be a boolean (was the preregistered falsifier observed?)",
            "result.evidence must be a non-empty list", "result.card_id must match card.id"])
        r = {"card_id": "H-HER-1", "verdict": "PARTIAL", "falsifier_hit": False, "evidence": [{"kind": "test", "ref": "x"}]}
        self.assertEqual(hc.check_result_against_card(c, r), [])
        r["verdict"] = "DONE"
        self.assertEqual(len(hc.check_result_against_card(c, r)), 1)


    def test_old_evidence_level_and_controls_roundtrip(self):
        c = hc.HypothesisCard(id="H-OLD", intent="intent", hypothesis="h", falsifier="f", baseline="b", witness="w",
                              non_claims=("n",), prereg_at="2026-12-20T00:00:00Z", evidence_level="S2",
                              controls=("No-channel", "Shuffled-channel", "Replay-channel"))
        d = c.to_dict()
        self.assertEqual(d["evidence_level"], "S2")
        self.assertEqual(d["controls"], ["No-channel", "Shuffled-channel", "Replay-channel"])
        self.assertEqual(hc.HypothesisCard.from_dict(d), c)

    def test_old_invalid_evidence_level_and_exceeds_card(self):
        with self.assertRaises(hc.HypothesisError):
            card(evidence_level="S9").to_dict()
        with self.assertRaises(hc.HypothesisError):
            card(controls=("ok", "")).to_dict()
        c = card(evidence_level="S1")
        r = {"card_id": "H-HER-1", "verdict": "PARTIAL", "falsifier_hit": False, "evidence": [{"kind": "test", "ref": "x"}], "evidence_level": "S3"}
        probs = hc.check_result_against_card(c, r)
        self.assertTrue(any("exceeds" in p for p in probs), probs)
        r["evidence_level"] = "S1"
        self.assertEqual(hc.check_result_against_card(c, r), [])
        r["evidence_level"] = "S7"
        self.assertTrue(any("must be one of" in p for p in hc.check_result_against_card(c, r)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
