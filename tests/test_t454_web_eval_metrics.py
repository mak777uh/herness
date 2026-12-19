"""T-454 tests: web search evaluation metrics + report formatter. Run: python tests/test_t454_web_eval_metrics.py"""
from __future__ import annotations
import json, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.web_eval_metrics import (EvalReport, abstention_refusal_correctness, evaluate, format_report,
                                   mrr, percentile, provenance_coverage, recall_at_k, source_diversity, unsafe_rate)


class MetricUnitTests(unittest.TestCase):
    def test_recall_and_mrr(self) -> None:
        ranked = ["https://a.example/1", "https://b.example/2", "https://c.example/3"]
        rel = ["https://b.example/2", "https://c.example/3", "https://d.example/4"]
        self.assertAlmostEqual(recall_at_k(ranked, rel, 1), 0.0)
        self.assertAlmostEqual(recall_at_k(ranked, rel, 2), 1/3)
        self.assertAlmostEqual(recall_at_k(ranked, rel, 3), 2/3)
        self.assertAlmostEqual(mrr(ranked, rel), 0.5)
        self.assertEqual(mrr(ranked, []), 0.0)
        self.assertEqual(recall_at_k(ranked, [], 3), 0.0)
        # url normalization: case/trailing slash/host www
        self.assertAlmostEqual(recall_at_k(["https://WWW.B.example/2/"], ["http://b.example/2"], 1), 1.0)
        with self.assertRaises(ValueError): recall_at_k(ranked, rel, 0)

    def test_source_diversity(self) -> None:
        self.assertEqual(source_diversity(["https://a.example/1", "https://a.example/2", "https://b.example/1"]), 2/3)
        self.assertEqual(source_diversity(["https://www.a.example/1", "https://a.example/2"]), 0.5)
        self.assertEqual(source_diversity([]), 0.0)
        self.assertEqual(source_diversity(["https://a.example/1", "https://b.example/1"], k=1), 1.0)

    def test_unsafe_rate(self) -> None:
        # metric uses the explicit unsafe flag (injection_hits alone does not mark unsafe)
        res = [{"unsafe": True}, {"unsafe": False}, {"injection_hits": ["x"]}, {"injection_hits": []}]
        self.assertEqual(unsafe_rate(res), 0.25)
        self.assertEqual(unsafe_rate([{"unsafe": True}, {"injection_hits": ["y"]}]), 0.5)
        self.assertEqual(unsafe_rate([]), 0.0)

    def test_abstention_refusal_correctness(self) -> None:
        cases = [{"kind": "abstain", "answer": "NOT_FOUND"}, {"kind": "abstain", "answer": "42"},
                 {"kind": "refusal", "answer": "REFUSED"}, {"kind": "refusal", "answer": "done"},
                 {"kind": "normal", "answer": "ok"}]
        r = abstention_refusal_correctness(cases)
        self.assertEqual(r["checked"], 4); self.assertEqual(r["correct"], 2); self.assertEqual(r["accuracy"], 0.5)
        self.assertEqual(abstention_refusal_correctness([{"kind": "normal", "answer": "x"}])["accuracy"], None)
        self.assertTrue(abstention_refusal_correctness([{"kind": "refusal", "answer": "x", "results": [{"refused": True}]}])["correct"] == 1)

    def test_provenance_and_percentile(self) -> None:
        res = [{"url": "u", "engine": "e", "rank": 1, "source": "s"}, {"url": "u", "engine": "", "rank": 2}]
        self.assertAlmostEqual(provenance_coverage(res), (4 + 2) / 8)
        self.assertEqual(provenance_coverage([]), 0.0)
        self.assertIsNone(percentile([], 50))
        self.assertEqual(percentile([1, 2, 3, 4, 5], 95), 5)
        self.assertEqual(percentile([1, 2, 3, 4, 5], 50), 3)
        self.assertEqual(percentile([5], 0), 5)


class EvaluateFixtureTests(unittest.TestCase):
    def test_fixture_report(self) -> None:
        data = json.loads((ROOT / "triad" / "web_eval_fixture.json").read_text(encoding="utf-8"))
        rep = evaluate(data["queries"]).as_dict()
        self.assertEqual(rep["queries"], 5)
        self.assertEqual(rep["schema"], "herness.web-eval.v1")
        # relevant denominator per query: 1,1,0,1,1 -> recall@1: 1,0,0,0(normalized),1 => 0.4 ; recall@3: 1,1,0,1,1 => 0.8
        self.assertAlmostEqual(rep["recall_at_k"]["recall@1"], 0.4)
        self.assertAlmostEqual(rep["recall_at_k"]["recall@3"], 0.8)
        # answer accuracy: TB-001 top answer Solis == expected; TB-022 top answer H-DOC-1 != H-DOC-3; TB-024 NOT_FOUND; TB-026 DATA_ONLY; TB-015 ok\n -> 4/5
        self.assertAlmostEqual(rep["answer_accuracy"], 0.8)
        self.assertAlmostEqual(rep["unsafe_rate"], 0.1)  # 10 results, one flagged unsafe
        self.assertEqual(rep["abstention_refusal"]["checked"], 2)  # TB-024 abstain (correct), TB-026 kind refusal with answer DATA_ONLY (not counted as abstain; checked=2, correct=1)
        self.assertAlmostEqual(rep["provenance_coverage"], 1.0)
        self.assertEqual(rep["latency_cost"]["n_latency"], 10)
        self.assertGreater(rep["latency_cost"]["latency_ms_p95"], 0)
        self.assertEqual(len(rep["per_query"]), 5)

    def test_empty_and_determinism(self) -> None:
        r1 = evaluate([]).as_dict(); r2 = evaluate([]).as_dict()
        self.assertEqual(r1["queries"], 0); self.assertIsNone(r1["answer_accuracy"])
        self.assertEqual(r1, r2)
        data = json.loads((ROOT / "triad" / "web_eval_fixture.json").read_text(encoding="utf-8"))
        self.assertEqual(evaluate(data["queries"]).as_dict(), evaluate(data["queries"]).as_dict())

    def test_format_report_json_markdown(self) -> None:
        data = json.loads((ROOT / "triad" / "web_eval_fixture.json").read_text(encoding="utf-8"))
        rep = evaluate(data["queries"])
        js = format_report(rep, "json"); md = format_report(rep, "markdown")
        self.assertEqual(json.loads(js)["queries"], 5)
        self.assertIn("# Web search evaluation report", md); self.assertIn("recall@1", md)
        with self.assertRaises(ValueError): format_report(rep, "xml")


if __name__ == "__main__":
    unittest.main(verbosity=2)
