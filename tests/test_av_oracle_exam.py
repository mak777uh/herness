"""T-621 tests for tools/av_oracle_exam.py — pure stdlib deterministic synthetic oracle exam.

Run: python -B -m unittest tests.test_av_oracle_exam -v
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

from tools import av_oracle_exam as o  # noqa: E402


class ScenarioTests(unittest.TestCase):
    def test_base_scene_has_four_roles_and_decoys(self):
        s = o.base_scene()
        roles = {e["role"] for e in s["elements"]}
        self.assertEqual(roles, {"label", "button", "textbox", "checkbox"})
        self.assertEqual(len(s["elements"]), 4)
        self.assertEqual(set(s["decoys"]), {"clock", "spinner", "caret"})
        for e in s["elements"]:
            self.assertEqual(len(e["rect"]), 4)

    def test_default_scenarios_cover_all_mutation_and_decoy_kinds(self):
        scs = o.default_scenarios()
        kinds = [k for s in scs for k in s["kinds"]]
        for k in o.MUTATION_KINDS + o.DECOY_KINDS:
            self.assertIn(k, kinds, k)
        self.assertEqual(len(scs), 10)
        self.assertTrue(all(len(s["frames"]) == len(s["kinds"]) + 1 for s in scs))

    def test_apply_mutation_is_deterministic_and_pure(self):
        base = o.base_scene(); copy_base = copy.deepcopy(base)
        for k in o.MUTATION_KINDS + o.DECOY_KINDS:
            a = o.apply_mutation(base, k, frame=0)
            b = o.apply_mutation(base, k, frame=0)
            self.assertEqual(a, b, k)
        self.assertEqual(base, copy_base)  # inputs not mutated
        with self.assertRaises(ValueError):
            o.apply_mutation(base, "nonsense")

    def test_mutation_effects_per_kind(self):
        b = o.base_scene()
        t = o.apply_mutation(b, "text_changed"); self.assertNotEqual(t["elements"][0]["text"], b["elements"][0]["text"])
        ap = o.apply_mutation(b, "appeared"); self.assertEqual(len(ap["elements"]), 5)
        g = o.apply_mutation(b, "gone"); self.assertEqual(len(g["elements"]), 3); self.assertNotIn("txt_name", [e["eid"] for e in g["elements"]])
        mv = o.apply_mutation(b, "moved"); self.assertEqual(mv["elements"][1]["rect"], [36, 52, 72, 26])
        rs = o.apply_mutation(b, "resized"); self.assertEqual(rs["elements"][2]["rect"][2], 190)
        ds = o.apply_mutation(b, "disabled"); self.assertFalse(ds["elements"][1]["enabled"])
        sh = o.apply_mutation(b, "shift_1px"); self.assertEqual(sh["elements"][3]["rect"], [17, 84, 110, 22])
        co = o.apply_mutation(b, "color_only"); self.assertNotEqual(co["pixels"]["color"], b["pixels"]["color"])
        self.assertEqual(co["elements"], b["elements"])  # colour only, no semantic change
        cl = o.apply_mutation(b, "clock"); self.assertEqual(cl["decoys"]["clock"], "10:31"); self.assertEqual(cl["elements"], b["elements"])
        ca = o.apply_mutation(b, "caret"); self.assertEqual(ca["decoys"]["caret"], 1); self.assertEqual(ca["elements"], b["elements"])
        sp = o.apply_mutation(b, "spinner"); self.assertEqual(sp["decoys"]["spinner"], 1); self.assertEqual(sp["elements"], b["elements"])

    def test_ground_truth_events_from_diff(self):
        sc = o.make_scenario("m", ["moved"])
        truth = o.ground_truth_events(sc)
        self.assertEqual(truth[1][0]["type"], "moved")
        self.assertEqual(truth[1][0]["eid"], "btn_save")
        # decoys/colour frames have empty truth
        for k in ("color_only", "clock", "caret", "spinner"):
            sc2 = o.make_scenario(k, [k])
            self.assertEqual(o.ground_truth_events(sc2)[1], [], k)
        # text change -> renamed; appeared/gone -> events
        self.assertEqual(o.ground_truth_events(o.make_scenario("t", ["text_changed"]))[1][0]["type"], "renamed")
        ap = o.ground_truth_events(o.make_scenario("a", ["appeared"]))[1]
        self.assertEqual(ap[0]["type"], "appeared"); self.assertEqual(ap[0]["role"], "button")
        gn = o.ground_truth_events(o.make_scenario("g", ["gone"]))[1]
        self.assertEqual(gn, [{"type": "gone", "eid": "txt_name"}])
        ds = o.ground_truth_events(o.make_scenario("d", ["disabled"]))[1]
        self.assertEqual(ds[0]["type"], "state"); self.assertFalse(ds[0]["enabled"])

    def test_diff_ignores_decoys_and_colour(self):
        a = o.base_scene(); b = copy.deepcopy(a)
        b["decoys"]["clock"] = "11:00"; b["decoys"]["caret"] = 1; b["pixels"]["color"] = "#000000"
        self.assertEqual(o.diff_frames(a, b), [])
        c = copy.deepcopy(a); c["elements"][1]["rect"] = [17, 44, 72, 26]
        d = o.diff_frames(a, c)
        self.assertEqual(len(d), 1); self.assertEqual(d[0]["type"], "moved"); self.assertEqual(d[0]["rect"], [17, 44, 72, 26])


class PerceiverTests(unittest.TestCase):
    def test_perfect_perceiver_scores_full(self):
        for sc in o.default_scenarios():
            m = o.evaluate(sc, o.perfect_perceiver(sc))
            self.assertEqual(m["mutation_recall"], 1.0, sc["name"])
            self.assertEqual(m["false_changes"], 0)
            self.assertEqual(m["id_churn"], 0.0)
            self.assertEqual(m["cer"], 0.0)
            self.assertEqual(m["element_recall"], 1.0)
            self.assertEqual(m["element_precision"], 1.0)

    def test_negative_ignores_moves_is_caught(self):
        sc = o.make_scenario("moved", ["moved"])
        m = o.evaluate(sc, o.negative_ignores_moves(sc))
        self.assertEqual(m["mutation_recall"], 0.0)
        self.assertFalse(m["mutations"][0]["detected"])
        self.assertEqual(m["element_recall"], 0.75)  # moved button no longer matches truth
        sh = o.make_scenario("shift_1px", ["shift_1px"])
        m2 = o.evaluate(sh, o.negative_ignores_moves(sh))
        self.assertEqual(m2["mutation_recall"], 0.0)
        # the ignoring perceiver still detects a renamed/disabled truth (not all or nothing)
        t = o.make_scenario("t", ["text_changed"])
        self.assertEqual(o.evaluate(t, o.negative_ignores_moves(t))["mutation_recall"], 1.0)

    def test_negative_noisy_decoys_false_change_rate(self):
        sc = o.make_scenario("decoys", ["clock", "caret", "spinner", "clock"])
        m = o.evaluate(sc, o.negative_noisy_decoys(sc))
        self.assertGreater(m["false_changes"], 0)
        # clock frame 1 -> 1 spurious; caret frame 2 -> 1; spinner frame 3 -> 1; clock frame 4 -> 1 => 4 frames
        self.assertEqual(m["false_change_frame_count"], 4)
        self.assertLess(m["mutation_precision"], 1.0)
        self.assertEqual(m["decoy_frames"], 4)
        # a perceiver emitting ONLY spurious events on decoy frames: precision 0
        nop = o.evaluate(sc, {i: [{"type": "moved", "eid": "btn_save", "rect": [0, 0, 1, 1]}] for i in range(1, 5)})
        self.assertEqual(nop["tp"], 0); self.assertEqual(nop["mutation_precision"], 0.0); self.assertEqual(nop["false_changes"], 4)
        self.assertEqual(nop["mutation_recall"], 1.0)  # no truth mutations to recall -> vacuously 1

    def test_mutation_precision_counts_spurious(self):
        sc = o.make_scenario("t", ["text_changed"])
        ev = o.perfect_perceiver(sc)
        ev[1].append({"type": "gone", "eid": "ghost"})
        m = o.evaluate(sc, ev)
        self.assertEqual((m["tp"], m["false_changes"]), (1, 1))
        self.assertEqual(m["mutation_precision"], 0.5)
        self.assertEqual(m["mutation_recall"], 1.0)

    def test_negative_id_churn_flagged(self):
        sc = o.make_scenario("moved", ["moved"])
        m = o.evaluate(sc, o.negative_id_churn(sc))
        self.assertGreater(m["churn_events"], 0)
        self.assertGreater(m["events_total"], 0)
        self.assertGreater(m["false_changes"], 0)
        self.assertLess(m["mutation_precision"], 1.0)
        # churn events are the appeared-with-fresh-id duplicates of unchanged elements
        self.assertGreaterEqual(m["churn_events"], 3)

    def test_cer_on_text_errors(self):
        sc = o.make_scenario("t", ["text_changed"])
        ev = o.perfect_perceiver(sc)
        for e in ev[1]:
            if e["type"] == "renamed":
                e["text"] = e["text"].replace("Invoice", "Inv0ice")
        m = o.evaluate(sc, ev)
        self.assertGreater(m["cer"], 0.0)
        self.assertLess(m["cer"], 0.2)
        # no perceiver: final label still has the base text, truth has the mutated text -> substantial CER
        none = o.evaluate(sc, None)
        self.assertLess(none["mutation_recall"], 1.0)
        self.assertGreater(none["cer"], 0.0)

    def test_no_perceiver_scores_zero_recall(self):
        sc = o.make_scenario("appeared", ["appeared"])
        m = o.evaluate(sc, None)
        self.assertEqual(m["mutation_recall"], 0.0)
        self.assertEqual(m["mutation_precision"], 1.0)  # no events -> precision vacuously 1, recall 0
        self.assertEqual(m["false_changes"], 0)

    def test_exam_runs_all_perceivers_and_catches_negatives(self):
        ex = o.run_exam()
        self.assertEqual(set(ex["perceivers"]), {"perfect", "negative_ignores_moves", "negative_noisy_decoys", "negative_id_churn", "no_perceiver"})
        perf = ex["perceivers"]["perfect"]["summary"]
        self.assertEqual(perf["mutation_recall_mean"], 1.0)
        self.assertEqual(perf["false_changes_total"], 0)
        self.assertEqual(perf["id_churn_mean"], 0.0)
        self.assertEqual(perf["cer_mean"], 0.0)
        self.assertEqual(perf["element_precision_min"], 1.0)
        neg1 = ex["perceivers"]["negative_ignores_moves"]["summary"]
        self.assertLess(neg1["mutation_recall_mean"], 1.0)
        neg2 = ex["perceivers"]["negative_noisy_decoys"]["summary"]
        self.assertGreater(neg2["false_changes_total"], 0)
        neg3 = ex["perceivers"]["negative_id_churn"]["summary"]
        self.assertLess(neg3["element_precision_min"], 1.0)
        none = ex["perceivers"]["no_perceiver"]["summary"]
        self.assertLess(none["mutation_recall_mean"], 1.0)
        # determinism of the exam
        ex2 = o.run_exam()
        self.assertEqual(json.dumps(ex, sort_keys=True), json.dumps(ex2, sort_keys=True))

    def test_cli_json_and_table(self):
        import subprocess, tempfile
        with tempfile.TemporaryDirectory(prefix="t621-") as td:
            out = Path(td) / "r.json"
            proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT / "tools" / "av_oracle_exam.py"), "--out", str(out)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
            self.assertEqual(proc.returncode, 0, proc.stderr[-300:])
            printed = json.loads(proc.stdout)
            self.assertEqual(printed["schema"], "agentview.oracle-exam.v1")
            full = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(full["perceivers"]["perfect"]["summary"]["mutation_recall_mean"], 1.0)
            table = o.summary_table(full)
            self.assertIn("| perfect |", table)
            self.assertIn("negative_ignores_moves", table)

    def test_latency_field_if_present(self):
        sc = o.make_scenario("m", ["moved"])
        m = o.evaluate(sc, o.perfect_perceiver(sc), perceive_ms=12.5)
        self.assertEqual(m["latency_ms"], 12.5)
        self.assertIsNone(o.evaluate(sc, o.perfect_perceiver(sc))["latency_ms"])


if __name__ == "__main__":
    unittest.main()
