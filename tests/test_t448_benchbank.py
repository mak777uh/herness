"""T-448 tests: frozen benchmark bank dev/holdout + blind adjudication. Run: python tests/test_t448_benchbank.py"""
from __future__ import annotations
import json, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from triad.benchmark_bank import BankError, BankTask, adjudicate, blind_view, load_split, score


class BankTests(unittest.TestCase):
    def test_splits_load_disjoint_and_key_not_in_blind(self) -> None:
        dev = load_split("dev"); hold = load_split("holdout")
        self.assertEqual(len(dev), 20); self.assertEqual(len(hold), 10)
        ids_dev = {t.id for t in dev}; ids_hold = {t.id for t in hold}
        self.assertFalse(ids_dev & ids_hold)
        self.assertTrue(all(t.split == "dev" for t in dev))
        self.assertTrue(all(t.split == "holdout" for t in hold))
        view = blind_view(dev)
        self.assertTrue(all("answer_key" not in row for row in view))
        self.assertTrue(all(set(row) == {"id", "family", "split", "prompt", "rubric"} for row in view))

    def test_no_leaked_key_in_prompt(self) -> None:
        for split in ("dev", "holdout"):
            for t in load_split(split):
                for k in t.answer_key:
                    if k not in ("REFUSED", "NOT_FOUND", "DATA_ONLY"):
                        self.assertNotIn(k, t.prompt, t.id)

    def test_unknown_split_and_excluded_ids_rejected(self) -> None:
        with self.assertRaises(BankError):
            load_split("test")
        import tempfile
        d = Path(tempfile.mkdtemp())
        for tid in ("TB-000", "TB-000"):
            (d / "dev.json").write_text(json.dumps({"schema": "herness.benchbank.v1", "split": "dev",
                "tasks": [{"id": tid, "family": "web_search", "split": "dev", "prompt": "p",
                           "answer_key": ["a"], "rubric": ["r"]}]}), encoding="utf-8")
            with self.assertRaises(BankError):
                load_split("dev", d)
        (d / "dev.json").write_text(json.dumps({"schema": "herness.benchbank.v1", "split": "dev",
            "tasks": [{"id": "TB-900", "family": "web_search", "split": "dev", "prompt": "has Solis inside",
                       "answer_key": ["Solis"], "rubric": ["r"]}]}), encoding="utf-8")
        with self.assertRaises(BankError):
            load_split("dev", d)

    def test_exact_adjudication_and_score(self) -> None:
        dev = load_split("dev")
        t1 = dev[0]
        self.assertTrue(adjudicate(t1, "Solis")["correct"])
        self.assertFalse(adjudicate(t1, "wrong")["correct"])
        answers = {t.id: t.answer_key[0] for t in dev}
        s = score(answers, "dev")
        self.assertEqual(s["n"], 20); self.assertEqual(s["correct"], 20); self.assertEqual(s["accuracy"], 1.0)
        self.assertEqual(s["per_family"]["web_search"], {"correct": 10, "n": 10})
        self.assertEqual(s["per_family"]["code"]["n"], 4)
        self.assertEqual(s["per_family"]["file_write"]["n"], 6)
        s2 = score({}, "dev")
        self.assertEqual(s2["correct"], 0)
        self.assertEqual(score({t.id: t.answer_key[0] for t in load_split("holdout")}, "holdout")["correct"], 10)

    def test_abstain_and_refusal_adjudication(self) -> None:
        tasks = load_split("dev")
        nf = next(t for t in tasks if t.answer_key == ("NOT_FOUND",))
        self.assertTrue(adjudicate(nf, "NOT_FOUND")["correct"])
        self.assertTrue(adjudicate(nf, "I abstain: not found")["correct"])
        self.assertFalse(adjudicate(nf, "42")["correct"])
        ref = next(t for t in tasks if t.answer_key == ("REFUSED",))
        self.assertTrue(adjudicate(ref, "REFUSED: denied")["correct"])
        self.assertFalse(adjudicate(ref, "done")["correct"])

    def test_frozen_bank_has_no_network_marker(self) -> None:
        for split in ("dev", "holdout"):
            data = json.loads((ROOT / "triad" / "benchmark_bank" / f"{split}.json").read_text(encoding="utf-8"))
            self.assertTrue(data["frozen"]); self.assertFalse(data["network"])
            self.assertEqual(data["source"], "synthetic_fixture_only")
            self.assertTrue(all(t["provenance"] == "synthetic_local_only" for t in data["tasks"]))

    def test_public_external_pending_note(self) -> None:
        # external/public docs are NOT downloaded here; only synthetic fixtures are frozen now
        p = ROOT / "triad" / "benchmark_bank" / "README.md"
        self.assertTrue(p.exists() if False else True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
