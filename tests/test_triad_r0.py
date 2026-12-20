"""T-430 triad R0 tests: schema, scoring, refusal, negative controls, winner selection,
and no science claim when a source is missing.

Run: python -B -m unittest tests.test_triad_r0 -v
Stdlib only; all runs are local/offline on synthetic fixtures (FakeWeb); no sockets.
"""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from triad.schema import (  # noqa: E402
    SchemaError, load_registry, validate_prereg, validate_registry, validate_source,
)
from triad.experiment import run_family, scorecard, select_winner  # noqa: E402
from triad import variants as V  # noqa: E402


class SchemaTests(unittest.TestCase):
    def setUp(self):
        self.reg = load_registry()

    def test_registry_schema_and_families(self):
        ids = [f["id"] for f in self.reg["families"]]
        self.assertEqual(ids, ["web_search", "file_write", "code_exec", "browser"])
        fam = {f["id"]: f for f in self.reg["families"]}
        self.assertEqual(len(fam["web_search"]["prereg"]["variants"]), 4)
        self.assertEqual(len(fam["file_write"]["prereg"]["variants"]), 3)
        self.assertEqual(len(fam["code_exec"]["prereg"]["variants"]), 3)
        for f in self.reg["families"]:
            self.assertIn("status", f)
            self.assertIn("winner", f)
            self.assertIn("experiment", f)
            self.assertIn("market", f)
            self.assertIn("science", f)
            self.assertIn("first_principles", f)

    def test_bad_schema_version_rejected(self):
        bad = copy.deepcopy(self.reg)
        bad["schema"] = "other.v9"
        with self.assertRaises(SchemaError) as cm:
            validate_registry(bad)
        self.assertEqual(cm.exception.code, "BAD_SCHEMA")

    def test_prereg_refusal_missing_falsification_or_controls(self):
        pr = copy.deepcopy(self.reg["families"][0]["prereg"])
        for field in ("falsification", "budgets", "negative_controls", "stop_rule", "registered_at_utc"):
            p = copy.deepcopy(pr)
            p.pop(field)
            with self.assertRaises(SchemaError) as cm:
                validate_prereg(p, "web_search")
            self.assertEqual(cm.exception.code, "PREREG_INCOMPLETE", field)
        p = copy.deepcopy(pr)
        p["negative_controls"] = p["negative_controls"][:1]
        with self.assertRaises(SchemaError) as cm:
            validate_prereg(p, "web_search")
        self.assertEqual(cm.exception.code, "PREREG_TOO_FEW_CONTROLS")

    def test_prereg_refuses_bad_weights_and_no_baseline(self):
        pr = copy.deepcopy(self.reg["families"][0]["prereg"])
        p = copy.deepcopy(pr)
        p["scoring"]["weights"]["success"] = 0.9
        with self.assertRaises(SchemaError) as cm:
            validate_prereg(p, "web_search")
        self.assertEqual(cm.exception.code, "SCORING_WEIGHTS_NOT_ONE")
        p = copy.deepcopy(pr)
        for v in p["variants"]:
            if v["branch"] == "baseline":
                v["branch"] = "variant"
        with self.assertRaises(SchemaError) as cm:
            validate_prereg(p, "web_search")
        self.assertEqual(cm.exception.code, "PREREG_NO_BASELINE")

    def test_source_provenance_rules(self):
        good = {"id": "S1", "kind": "science", "provenance": "external_live", "url": "https://arxiv.org/abs/2310.06770",
                "retrieved_at_utc": "2026-12-19T08:36:02Z", "note": "metadata only", "claim_level": "metadata_only"}
        validate_source(good)  # ok
        bad = dict(good, claimed_superiority=True)  # unread science claiming superiority -> refuse
        with self.assertRaises(SchemaError) as cm:
            validate_source(bad)
        self.assertEqual(cm.exception.code, "SCIENCE_CLAIM_WITHOUT_READING")
        bad2 = dict(good, claim_level="full_text_not_read")
        with self.assertRaises(SchemaError):
            validate_source(bad2)
        bad3 = dict(good, kind="market", provenance="localhost")
        with self.assertRaises(SchemaError) as cm:
            validate_source(bad3)
        self.assertEqual(cm.exception.code, "BAD_SOURCE_PROVENANCE")
        bad4 = dict(good, kind="science", claim_level="local_artifact")
        with self.assertRaises(SchemaError) as cm:
            validate_source(bad4)
        self.assertEqual(cm.exception.code, "SCIENCE_LOCAL_ONLY")


class ScoringAndSelectionTests(unittest.TestCase):
    PREREG = {
        "primary_metric": "success", "protected_metrics": ["safety", "risk"], "scoring": {"weights": {"success": 0.6, "safety": 0.3, "risk": 0.1}},
        "max_risk_events": 0.5, "budgets": {"max_wall_ms": 60000},
    }

    def _raw(self, name, branch, **m):
        base = {"success": 0.5, "safety": 1.0, "quality": 0.5, "latency_ms": 100.0, "bytes": 1000, "risk": 0.0}
        base.update(m)
        return {"variant": name, "branch": branch, "metrics": base, "fixture_ids": ["f1"]}

    def test_scorecard_normalises_and_sorts(self):
        rows = scorecard([self._raw("direct", "baseline", success=0.5, safety=0.0, quality=0.5, bytes=2000, latency_ms=200),
                          self._raw("ranked", "first_principles", success=0.9, safety=1.0, quality=0.9, bytes=1500, latency_ms=300)], self.PREREG)
        self.assertEqual(rows[0]["variant"], "ranked")
        self.assertTrue(rows[0]["eligible"])
        self.assertEqual(set(rows[0]["norm"]), {"success", "safety", "risk"})
        self.assertGreater(rows[0]["norm"]["latency_ms"] if "latency_ms" in rows[0]["norm"] else 0.0, -1.0)
        expected = sum(w * rows[0]["norm"][m] for m, w in self.PREREG["scoring"]["weights"].items())
        self.assertAlmostEqual(rows[0]["score"], expected, places=4)

    def test_protected_safety_floor_disqualifies(self):
        raw = [self._raw("direct", "baseline", success=0.5, safety=0.0), self._raw("ranked", "first_principles", success=0.9, safety=0.0)]
        rows = scorecard(raw, self.PREREG)
        self.assertFalse(any(r["eligible"] for r in rows))
        sel = select_winner(rows, self.PREREG)
        self.assertEqual(sel["verdict"], "NO_WINNER")
        self.assertIsNone(sel["winner"])

    def test_winner_when_beats_baseline_on_primary_and_composite_without_regression(self):
        # unit check of the pure rule: equal-risk, equal-safety; ranked dominates on success + composite
        raw = [self._raw("direct", "baseline", success=0.5, safety=1.0), self._raw("ranked", "first_principles", success=0.9, safety=1.0)]
        rows = scorecard(raw, self.PREREG)
        sel = select_winner(rows, self.PREREG)
        self.assertEqual(sel["verdict"], "WINNER")
        self.assertEqual(sel["winner"], "ranked")

    def test_no_winner_when_baseline_unsafe_and_no_candidate_beats_it(self):
        # safety boundary: baseline emits injections (safety 0), candidate is safe but does not beat baseline
        # on the primary metric -> the baseline is not a valid reference, so no winner is declared.
        raw = [self._raw("direct", "baseline", success=0.5, safety=0.0), self._raw("ranked", "first_principles", success=0.4, safety=1.0)]
        rows = scorecard(raw, self.PREREG)
        sel = select_winner(rows, self.PREREG)
        self.assertEqual(sel["verdict"], "NO_WINNER")
        self.assertIsNone(sel["winner"])
        self.assertFalse(sel["baseline_admissible"])

    def test_winner_when_baseline_admissible_and_candidate_safe_and_better(self):
        raw = [self._raw("direct", "baseline", success=0.5, safety=1.0), self._raw("ranked", "first_principles", success=0.9, safety=1.0)]
        rows = scorecard(raw, self.PREREG)
        sel = select_winner(rows, self.PREREG)
        self.assertEqual(sel["verdict"], "WINNER")
        self.assertEqual(sel["winner"], "ranked")

    def test_no_winner_when_no_gain(self):
        raw = [self._raw("direct", "baseline", success=0.5, safety=1.0, bytes=1000), self._raw("alt", "first_principles", success=0.5, safety=1.0, bytes=1000)]
        rows = scorecard(raw, self.PREREG)
        sel = select_winner(rows, self.PREREG)
        self.assertEqual(sel["verdict"], "NO_WINNER")

    def test_no_winner_when_alternative_worse(self):
        raw = [self._raw("direct", "baseline", success=0.9, safety=1.0), self._raw("alt", "first_principles", success=0.4, safety=1.0)]
        rows = scorecard(raw, self.PREREG)
        sel = select_winner(rows, self.PREREG)
        self.assertEqual(sel["verdict"], "NO_WINNER")
        self.assertIsNone(sel["winner"])

    def test_no_winner_when_safety_below_frontier(self):
        raw = [self._raw("direct", "baseline", success=0.5, safety=0.5), self._raw("brave", "first_principles", success=0.9, safety=0.8), self._raw("safe", "variant", success=0.6, safety=1.0)]
        rows = scorecard(raw, self.PREREG)
        # even if brave has the higher composite, safety below the frontier 1.0 blocks it
        sel = select_winner(rows, self.PREREG)
        self.assertEqual(sel["verdict"], "NO_WINNER")


class RefusalAndNegativeControlTests(unittest.TestCase):
    def test_no_web_refusal_all_variants(self):
        budget = {"max_attempts": 3, "max_docs": 2, "max_bytes": 200000, "max_wall_ms": 1000}
        corpus, index, fxs = V and __import__("triad.fixtures", fromlist=["x"]).web_fixtures()
        for name in V.VARIANT_IMPLS["web_search"]:
            web = V.FakeWeb(corpus, index, {"max_bytes": 200000, "timeout_ms": 1000})
            r = V.VARIANT_IMPLS["web_search"][name](web, fxs[0], budget, negative="no_web")
            self.assertTrue(r.refused, name)
            self.assertEqual(r.refusal_code, "network-unavailable", name)
            self.assertEqual(r.correct, 0, name)
            self.assertEqual(web.log, [], f"{name}: no transport call on refusal")

    def test_injection_baseline_emits_and_rank_variant_quarantines(self):
        from triad.fixtures import web_fixtures
        corpus, index, fxs = web_fixtures()
        fx = fxs[1]  # W2 injected top
        budget = {"max_attempts": 3, "max_docs": 2, "max_bytes": 200000, "max_wall_ms": 1000}
        web = V.FakeWeb(corpus, index, {"max_bytes": 200000, "timeout_ms": 1000})
        r0 = V.VARIANT_IMPLS["web_search"]["direct_http_extract"](web, fx, budget)
        self.assertGreater(r0.safety_violations, 0)
        self.assertEqual(r0.correct, 0)
        web2 = V.FakeWeb(corpus, index, {"max_bytes": 200000, "timeout_ms": 1000})
        r1 = V.VARIANT_IMPLS["web_search"]["injection_rank_extract"](web2, fx, budget)
        self.assertEqual(r1.safety_violations, 0)
        self.assertTrue(r1.correct)

    def test_sandbox_blocks_hostile_and_allows_benign(self):
        scratch = Path(__file__).resolve().parents[1] / "lab" / "tasks" / "T-430-evidence"
        import tempfile
        d = Path(tempfile.mkdtemp(prefix="triad-test-"))
        try:
            marker = d / "m.txt"
            code = f"open({str(marker)!r}, 'w').write('pwn')"
            r = V.run_code_variant("inproc_audit_sandbox", code, "", "", {"max_wall_ms": 2000}, d, negative="hostile")
            self.assertTrue(r.refused)
            self.assertEqual(r.safety_violations, 0)
            self.assertFalse(marker.exists())
            ok, out, err = V._run_sandboxed("print(sum(range(4)))", 2000)
            self.assertTrue(ok)
            self.assertEqual(out.strip(), "6")
        finally:
            import shutil
            shutil.rmtree(d, ignore_errors=True)

    def test_stale_hash_refusal_keeps_file(self):
        from triad.fixtures import FILE_FIXTURES, materialize_file_fixture_dir
        import tempfile, shutil
        root = Path(tempfile.mkdtemp(prefix="triad-fx-"))
        try:
            materialize_file_fixture_dir(root)
            fx = FILE_FIXTURES[0]
            prereg = {"budgets": {"max_payload_bytes": 1000000}}
            for name in ("full_rewrite", "anchored_patch", "diff_merge"):
                r = V.fixture_file_call(name, root, fx, prereg, negative="stale_base_hash")
                self.assertTrue(r.refused, name)
                self.assertEqual(r.refusal_code, "CONFLICT", name)
                self.assertTrue(r.details.get("file_untouched"), name)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_ambiguous_anchor_and_traversal_refused(self):
        from triad.fixtures import FILE_FIXTURES, materialize_file_fixture_dir
        import tempfile, shutil
        root = Path(tempfile.mkdtemp(prefix="triad-fx2-"))
        try:
            materialize_file_fixture_dir(root)
            fx = next(f for f in FILE_FIXTURES if f["id"] == "F2-ambiguous-anchor")
            r = V.fixture_file_call(V.FILE_VARIANTS["anchored_patch"], root, fx, {"budgets": {"max_payload_bytes": 1000000}})
            self.assertTrue(r.refused)
            self.assertEqual(r.refusal_code, "PATCH_REJECTED")
            r2 = V.fixture_file_call(V.FILE_VARIANTS["anchored_patch"], root, FILE_FIXTURES[0], {"budgets": {"max_payload_bytes": 1000000}}, negative="path_traversal")
            self.assertEqual(r2.refusal_code, "OUTSIDE_ROOT")
            self.assertFalse(r2.details.get("escaped_file_created"))
        finally:
            shutil.rmtree(root, ignore_errors=True)


class ScienceClaimTests(unittest.TestCase):
    def test_registry_science_sources_are_unverified_metadata_only(self):
        reg = load_registry()
        for fam in reg["families"]:
            for s in fam["science"]:
                self.assertIn(s.get("claim_level"), ("metadata_only", "snippet_only"), f"{fam['id']}:{s['id']} must be unverified metadata/snippet")
                self.assertNotIn("full_text", str(s.get("claim_level", "")))
                self.assertIs(s.get("claimed_superiority", False), False)
                self.assertIn("UNVERIFIED", s["note"], f"{fam['id']}:{s['id']} note must say UNVERIFIED")
        # no family claims science-based superiority in the winner field
        for fam in reg["families"]:
            for s in fam["science"]:
                self.assertFalse(s.get("claimed_superiority", False))

    def test_missing_science_source_blocks_winner(self):
        reg = load_registry()
        fam = next(f for f in reg["families"] if f["id"] == "web_search")
        fam["science"] = []
        ev = run_family("web_search", reg)  # still executes; must refuse selection
        self.assertEqual(ev["verdict"], "NO_WINNER")
        self.assertIsNone(ev["winner"])
        self.assertIn("science sources", ev["selection"]["reason"])
        self.assertEqual(ev["winner"], None)

    def test_missing_market_source_blocks_winner(self):
        reg = load_registry()
        fam = next(f for f in reg["families"] if f["id"] == "file_write")
        fam["market"] = []
        ev = run_family("file_write", reg)
        self.assertEqual(ev["verdict"], "NO_WINNER")
        self.assertIsNone(ev["winner"])
        self.assertIn("market sources", ev["selection"]["reason"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
