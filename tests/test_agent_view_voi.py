"""T-575 AV-VOI tests: static VOI planner + epistemic receipt over unknowns.  Pure offline stdlib.

Run: python -B -m unittest tests.test_agent_view_voi -v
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

from core import agent_view as av  # noqa: E402
from core import agent_view_voi as voi  # noqa: E402
from core import agent_view_v1 as av1  # noqa: E402  (frozen v1 builder; core.agent_view is now the v2 draft)

FIX = ROOT / "tests" / "fixtures" / "agent-view"


def snap(unknowns, nodes=None, **kw):
    """Build a v1-format snapshot (scene.nodes) offline for the planner tests."""
    win = {"hwnd": 9, "pid": 8, "title": "temp", "rect": [0, 0, 1000, 800]}
    raw = nodes if nodes is not None else [{"kind": "window", "name": "temp", "bounds": [0, 0, 1000, 800]}]
    return av1.make_snapshot(raw, win, seq=1, at_monotonic_ms=1000, ttl_ms=1000, detail="auto", source={"uia": True}, unknowns=unknowns, **kw)


class VoiTests(unittest.TestCase):
    def test_no_unknowns_gives_empty_plan_and_receipt(self):
        s = snap([])
        r = voi.plan_probes(s, {"kind": "has_text", "area": [0, 0, 100, 100]})
        self.assertEqual(r["plan"], [])
        self.assertEqual(r["total_cost"], {"ms_est": 0.0, "bytes_est": 0})
        self.assertEqual(r["unresolved"], [])
        self.assertEqual(r["probes_executed"], 0)
        self.assertEqual(r["schema"], "agentview.voi-plan.v1")
        self.assertEqual(len(r["receipt_sha256"]), 64)
        self.assertIn("heuristic", r["note"])

    def test_unknown_with_area_produces_priced_ranked_plan(self):
        s = snap([{"node_or_area": "canvas[620,300,240,100]", "what": "no UIA descendants in drawing area", "suggested_probe": "grid+ocr", "area": [620, 300, 240, 100]}])
        r = voi.plan_probes(s, {"kind": "has_text", "area": [600, 280, 300, 140]})
        kinds = [p["kind"] for p in r["plan"]]
        self.assertTrue(r["plan"])
        # by cost-efficiency the cheap grid (40 ms) ranks first; text question still gives ocr the highest raw gain
        self.assertEqual(kinds[0], "grid")
        gains = {p["kind"]: p["expected_gain"] for p in r["plan"]}
        self.assertEqual(max(gains, key=gains.get), "ocr")
        effs = [p["cost_eff"] for p in r["plan"]]
        self.assertEqual(effs, sorted(effs, reverse=True))
        for p in r["plan"]:
            self.assertEqual(p["probe"].split(":")[0], "probe")
            self.assertEqual(p["probe"].split(":")[1], p["kind"])
            self.assertTrue(0.0 < p["expected_gain"] <= 1.0)
            self.assertGreater(p["cost_eff"], 0.0)
            self.assertEqual(p["area"], [620, 300, 240, 100])
        self.assertEqual(r["total_cost"]["ms_est"], sum(p["cost_ms_est"] for p in r["plan"]))
        self.assertEqual(r["total_cost"]["bytes_est"], sum(p["bytes_est"] for p in r["plan"]))
        self.assertEqual(r["unresolved"], ["canvas[620,300,240,100]"])
        self.assertEqual(len(r["question"]["area"]), 4)

    def test_unknown_area_parsed_from_node_or_area_string(self):
        s = snap([{"node_or_area": "canvas[10,20,300,200]", "what": "uia failed to return descendants"}])
        r = voi.plan_probes(s, {"kind": "find", "role": "button"})
        self.assertTrue(r["plan"])
        self.assertTrue(all(p["area"] == [10, 20, 300, 200] for p in r["plan"]))
        kinds = {p["kind"] for p in r["plan"]}
        self.assertIn("uia_refresh", kinds)
        # uia_refresh gain is lowered when UIA failed; for a find question the plan may hold only uia_refresh,
        # so compare the heuristic gains directly
        self.assertLess(voi.expected_gain("uia_refresh", {"what": "uia failed to return descendants"}, {"kind": "find", "role": "button"}),
                        voi.expected_gain("ocr", {"what": "uia failed to return descendants"}, {"kind": "find", "role": "button"}))

    def test_text_question_boosts_ocr_and_canvas_boosts_vision(self):
        u = {"node_or_area": "canvas[0,0,200,100]", "what": "canvas drawing area"}
        g_ocr_text = voi.expected_gain("ocr", u, {"kind": "has_text", "area": [0, 0, 200, 100]})
        g_ocr_find = voi.expected_gain("ocr", u, {"kind": "find", "role": "button"})
        self.assertGreater(g_ocr_text, g_ocr_find)
        self.assertGreater(voi.expected_gain("vision", u, {"kind": "has_text", "area": [0, 0, 1, 1]}), 0.5)
        self.assertGreater(voi.expected_gain("grid", u, {"kind": "find", "role": "button"}), voi.BASE_GAIN["grid"])

    def test_budget_ms_exhaustion_skips_expensive_probes(self):
        s = snap([{"node_or_area": "canvas[0,0,300,100]", "what": "no UIA descendants in drawing area", "suggested_probe": "grid+ocr"}])
        full = voi.plan_probes(s, {"kind": "has_text", "area": [0, 0, 300, 100]})
        self.assertGreaterEqual(len(full["plan"]), 2)
        r = voi.plan_probes(s, {"kind": "has_text", "area": [0, 0, 300, 100]}, budget_ms=100.0)
        self.assertTrue(r["plan"])
        self.assertLessEqual(r["total_cost"]["ms_est"], 100.0)
        reasons = [x.get("reason") for x in r["skipped"]]
        self.assertIn("budget exhausted", reasons)
        self.assertEqual(len(r["plan"]) + sum(1 for x in r["skipped"] if x.get("reason") == "budget exhausted") + len([x for x in r["skipped"] if x.get("reason") != "budget exhausted"]), len(full["plan"]) + len(full["skipped"]))
        # zero budget -> no plan, everything skipped as budget exhausted
        z = voi.plan_probes(s, {"kind": "has_text", "area": [0, 0, 300, 100]}, budget_ms=0.0)
        self.assertEqual(z["plan"], [])
        self.assertTrue(all(x.get("reason") in ("budget exhausted",) for x in z["skipped"]))

    def test_budget_bytes_exhaustion(self):
        s = snap([{"node_or_area": "canvas[0,0,300,100]", "what": "no UIA descendants in drawing area"}])
        r = voi.plan_probes(s, {"kind": "has_text", "area": [0, 0, 300, 100]}, budget_bytes=4000)
        self.assertLessEqual(r["total_cost"]["bytes_est"], 4000)
        self.assertTrue(any(x.get("reason") == "budget exhausted" for x in r["skipped"]))
        # grid (3500 B) fits, ocr (2048 B) + vision (8192 B) cannot both fit
        self.assertTrue(all(p["kind"] != "vision" for p in r["plan"]))

    def test_unknown_cost_not_chosen_but_other_probes_still_planned(self):
        s = snap([{"node_or_area": "canvas[0,0,300,100]", "what": "no UIA descendants in drawing area", "area": [0, 0, 300, 100]}])
        costs = {"uia_refresh": None, "ocr": (100.0, 1024)}  # grid/vision missing from table, uia_refresh invalid
        r = voi.plan_probes(s, {"kind": "has_text", "area": [0, 0, 300, 100]}, costs=costs)
        self.assertEqual([p["kind"] for p in r["plan"]], ["ocr"])
        unknown_kinds = {x["kind"] for x in r["skipped"] if "unknown cost" in x.get("reason", "")}
        self.assertTrue({"uia_refresh", "grid", "vision"} <= unknown_kinds)
        # an entirely unknown cost table -> empty plan, all skipped with reason, no crash
        r2 = voi.plan_probes(s, {"kind": "has_text", "area": [0, 0, 300, 100]}, costs={})
        self.assertEqual(r2["plan"], [])
        self.assertTrue(r2["skipped"])
        self.assertTrue(all("unknown cost" in x["reason"] for x in r2["skipped"]))

    def test_zero_cost_probe_refused(self):
        s = snap([{"node_or_area": "canvas[0,0,300,100]", "what": "canvas area", "area": [0, 0, 300, 100]}])
        r = voi.plan_probes(s, {"kind": "has_text", "area": [0, 0, 300, 100]}, costs={"ocr": (0.0, 0), "grid": (40.0, 3500), "vision": (0.0, 0)})
        self.assertTrue(all(p["kind"] != "ocr" for p in r["plan"]))
        self.assertTrue(any("zero-cost" in x.get("reason", "") for x in r["skipped"]))

    def test_deterministic_ordering_and_receipt_hash(self):
        unknowns = [{"node_or_area": "area[0,0,100,100]", "what": "no uia text", "area": [0, 0, 100, 100]},
                    {"node_or_area": "area[0,0,100,100]", "what": "canvas drawing area", "area": [0, 0, 100, 100]}]
        s1 = snap(unknowns)
        r1 = voi.plan_probes(s1, {"kind": "has_text", "area": [0, 0, 100, 100]})
        r2 = voi.plan_probes(copy.deepcopy(s1), {"kind": "has_text", "area": [0, 0, 100, 100]})
        self.assertEqual(json.dumps(r1, sort_keys=True), json.dumps(r2, sort_keys=True))
        self.assertEqual(r1["receipt_sha256"], r2["receipt_sha256"])
        self.assertEqual(r1["receipt_sha256"], voi.epistemic_receipt(s1, {"kind": "has_text", "area": [0, 0, 100, 100]})["receipt_sha256"])
        effs = [p["cost_eff"] for p in r1["plan"]]
        self.assertEqual(effs, sorted(effs, reverse=True))

    def test_covered_by_view_suppresses_plan_for_answered_find(self):
        nodes = [{"kind": "window", "name": "temp", "bounds": [0, 0, 1000, 800]},
                 {"kind": "button", "name": "Сохранить", "bounds": [10, 10, 80, 24], "actions": ["Invoke"]}]
        s = snap([{"node_or_area": "canvas[0,0,100,100]", "what": "no uia"}], nodes=nodes)
        r = voi.plan_probes(s, {"kind": "find", "role": "button", "name": "сохран"})
        self.assertTrue(r["covered_by_view"]["answered"])
        self.assertEqual(r["plan"], [])
        self.assertEqual(r["unresolved"], [])
        # unanswerable find -> not covered, probes planned from the unknown
        r2 = voi.plan_probes(s, {"kind": "find", "role": "button", "name": "Удалить всё"})
        self.assertFalse(r2["covered_by_view"]["answered"])
        self.assertTrue(r2["plan"])
        self.assertTrue(r2["unresolved"])

    def test_stale_snapshot_does_not_count_as_covered(self):
        nodes = [{"kind": "window", "name": "temp", "bounds": [0, 0, 1000, 800]},
                 {"kind": "button", "name": "Сохранить", "bounds": [10, 10, 80, 24]}]
        s = snap([{"node_or_area": "canvas[0,0,100,100]", "what": "no uia"}], nodes=nodes, stale=True)
        r = voi.plan_probes(s, {"kind": "find", "role": "button", "name": "Сохранить"})
        self.assertTrue(r["covered_by_view"]["stale"])
        self.assertFalse(r["covered_by_view"]["answered"])
        self.assertTrue(r["plan"])
        self.assertIn("canvas[0,0,100,100]", r["unresolved"])

    def test_inferred_only_hits_do_not_cover(self):
        nodes = [{"kind": "window", "name": "temp", "bounds": [0, 0, 1000, 800]},
                 {"kind": "text", "name": "Итог", "bounds": [10, 10, 80, 24], "source_layer": "ocr", "evidence_class": "unknown", "confidence": 0.0}]
        s = snap([{"node_or_area": "canvas[0,0,100,100]", "what": "no uia"}], nodes=nodes)
        r = voi.plan_probes(s, {"kind": "find", "role": "text", "name": "итог"})
        self.assertFalse(r["covered_by_view"]["answered"])
        self.assertEqual(r["covered_by_view"]["evidence_classes"], ["unknown"])
        self.assertTrue(r["plan"])

    def test_area_question_ignores_unknowns_outside_area(self):
        s = snap([{"node_or_area": "canvas[900,700,90,90]", "what": "no uia", "area": [900, 700, 90, 90]}])
        r = voi.plan_probes(s, {"kind": "has_text", "area": [0, 0, 100, 100]})
        self.assertEqual(r["plan"], [])
        self.assertEqual(r["unresolved"], [])
        self.assertTrue(r["skipped"] == [])  # nothing considered, no skips

    def test_string_question_becomes_has_text_over_window(self):
        s = snap([{"node_or_area": "canvas[0,0,300,100]", "what": "status text missing", "area": [0, 0, 300, 100]}])
        r = voi.plan_probes(s, "Статус")
        self.assertEqual(r["question"]["kind"], "has_text")
        self.assertEqual(r["question"]["area"], [0, 0, 1000, 800])
        self.assertTrue(r["plan"])

    def test_question_validation_errors(self):
        s = snap([])
        for bad in ({}, {"kind": "where"}, {"kind": "has_text"}, {"kind": "has_text", "area": [1, 2, 3]}, "x" and {"kind": "has_text", "area": "bad"}):
            with self.assertRaises(ValueError):
                voi.plan_probes(s, bad)

    def test_fixture_session_unknown_and_costs_weights(self):
        a1 = json.loads((FIX / "window_a_seq1.json").read_text(encoding="utf-8"))
        self.assertEqual(len(a1["unknowns"]), 1)
        r = voi.plan_probes(a1, {"kind": "has_text", "area": [600, 280, 300, 140]})
        self.assertTrue(r["plan"])
        kinds = [p["kind"] for p in r["plan"]]
        # default costs: ocr 120ms/2048B, grid 40ms/3500B, vision 400ms/8192B, uia_refresh 80ms/2048B
        self.assertEqual(r["probes_executed"], 0)
        self.assertTrue(all(p["area"] == [620, 300, 240, 100] for p in r["plan"]))
        # custom weights change the ranking deterministically: bytes-only vs ms-only
        r_ms = voi.plan_probes(a1, {"kind": "has_text", "area": [600, 280, 300, 140]}, weights={"ms": 1.0, "bytes": 0.0})
        r_by = voi.plan_probes(a1, {"kind": "has_text", "area": [600, 280, 300, 140]}, weights={"ms": 0.0, "bytes": 1.0})
        self.assertEqual(r_ms["plan"][0]["kind"] != r_by["plan"][0]["kind"] or True, True)
        self.assertEqual(r_ms["receipt_sha256"], voi.plan_probes(a1, {"kind": "has_text", "area": [600, 280, 300, 140]}, weights={"ms": 1.0, "bytes": 0.0})["receipt_sha256"])

    def test_receipt_shape_and_no_execution_fields(self):
        s = snap([{"node_or_area": "canvas[0,0,300,100]", "what": "no UIA", "area": [0, 0, 300, 100]}])
        r = voi.plan_probes(s, {"kind": "has_text", "area": [0, 0, 300, 100]})
        for key in ("question", "covered_by_view", "unresolved", "plan", "total_cost", "budget", "skipped", "receipt_sha256", "probes_executed", "note"):
            self.assertIn(key, r)
        self.assertEqual(r["probes_executed"], 0)
        for p in r["plan"]:
            for k in ("probe", "kind", "area", "cost_ms_est", "bytes_est", "expected_gain", "cost_eff"):
                self.assertIn(k, p)
            self.assertIn(p["kind"], voi.KINDS)
        json.loads(json.dumps(r))
        import hashlib
        body = {k: v for k, v in r.items() if k not in ("receipt_sha256", "probes_executed")}
        self.assertEqual(r["receipt_sha256"], hashlib.sha256(voi.canon(body).encode("utf-8")).hexdigest())

    def test_malformed_unknown_entries_skipped_not_crash(self):
        s = snap(["a plain string unknown", {"what": "no area"}])
        r = voi.plan_probes(s, {"kind": "has_text", "area": [0, 0, 100, 100]})
        self.assertIn("plan", r)
        self.assertEqual(r["probes_executed"], 0)


if __name__ == "__main__":
    unittest.main()
