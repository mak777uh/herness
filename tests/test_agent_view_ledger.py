"""T-590 tests for core.agent_view_ledger + tools.av_ledger_demo (effect-contract ledger, synthetic only).

Run: python -B -m unittest tests.test_agent_view_ledger -v
"""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import agent_view_ledger as lg  # noqa: E402
from tools import av_fixture_app as fx  # noqa: E402
from tools import av_ledger_demo as demo  # noqa: E402

PRE = {"role": "checkbox", "automation_id": "agree"}
TRUE = {"chkAgree": True}
FALSE = {"chkAgree": False}


class PosteriorTests(unittest.TestCase):
    def test_beta_prior(self):
        led = lg.EffectLedger()
        p0 = led.posterior("checkbox", "toggle")
        self.assertEqual((p0.alpha, p0.beta, p0.samples), (1.0, 1.0, 0))
        self.assertEqual(p0.mean, 0.5)
        self.assertEqual(p0.to_dict(), {"alpha": 1.0, "beta": 1.0, "mean": 0.5, "samples": 0})

    def test_beta_updates_per_expected_delta(self):
        led = lg.EffectLedger()
        # one explicit contract: toggle must yield chkAgree=True
        led.record_transition(PRE, "toggle", TRUE, predicted_delta=TRUE)
        led.record_transition(PRE, "toggle", FALSE, predicted_delta=TRUE)
        p = led.posterior("checkbox", "toggle", delta=TRUE)
        self.assertEqual((p.alpha, p.beta, p.samples), (2.0, 2.0, 2))
        self.assertAlmostEqual(p.mean, 0.5)
        lo, hi = p.interval95()
        self.assertLess(lo, 0.5)
        self.assertGreater(hi, 0.5)
        # most frequent delta is now a tie TRUE/FALSE -> deterministic tie-break "chkagree=false";
        # the outcome evidence must be requested for that delta explicitly
        self.assertEqual(led._top_delta("checkbox", "toggle"), "chkagree=false")
        self.assertEqual(led.posterior("checkbox", "toggle").to_dict(), {"alpha": 1.0, "beta": 1.0, "mean": 0.5, "samples": 0})
        # after three matching observations the running top delta is TRUE and has evidence
        for _ in range(3):
            led.record_transition(PRE, "toggle", TRUE)
        self.assertEqual(led._top_delta("checkbox", "toggle"), "chkagree=true")
        top = led.posterior("checkbox", "toggle")
        self.assertGreater(top.alpha, 1.0)
        self.assertEqual(top.alpha + top.beta - 2, top.samples)

    def test_status_never_auto_promoted_to_observed(self):
        led = lg.EffectLedger()
        for _ in range(5):
            r = led.record_transition(PRE, "toggle", TRUE, predicted_delta=TRUE)
            self.assertNotEqual(r["status"], "observed")
        self.assertEqual(led.predict(PRE, "toggle", delta=TRUE)["status"], "supported")
        self.assertEqual(led.posterior("checkbox", "toggle", delta=TRUE).to_dict(), {"alpha": 6.0, "beta": 1.0, "mean": 0.857143, "samples": 5})
        # ghosts alone: predicted only; counters get total only, no successes/failures, no observed
        ghost = lg.EffectLedger()
        for _ in range(50):
            ghost.record_transition(PRE, "toggle", TRUE, observed=False)
        pred = ghost.predict(PRE, "toggle")
        self.assertEqual(pred["status"], "predicted")
        self.assertEqual(pred["predicted_delta"], "chkagree=true")
        c = ghost.counters[("checkbox", "toggle")]
        self.assertEqual((c.successes, c.failures, c.total), (0, 0, 50))
        self.assertEqual(ghost._observed, set())
        self.assertEqual(ghost.posterior("checkbox", "toggle").to_dict()["alpha"], 1.0)

    def test_confirmed_transition_is_observed_only_when_explicit_and_consistent(self):
        led = lg.EffectLedger()
        led.record_transition(PRE, "toggle", TRUE, predicted_delta=TRUE, confirmed=False)
        self.assertNotEqual(led.predict(PRE, "toggle", delta=TRUE)["status"], "observed")
        led.record_transition(PRE, "toggle", TRUE, predicted_delta=TRUE, confirmed=True)
        self.assertEqual(led.predict(PRE, "toggle", delta=TRUE)["status"], "observed")
        # observed=False + confirmed=True cannot smuggle a confirmed state
        led2 = lg.EffectLedger()
        led2.record_transition(PRE, "toggle", TRUE, observed=False, confirmed=True, predicted_delta=TRUE)
        self.assertNotEqual(led2.predict(PRE, "toggle", delta=TRUE)["status"], "observed")
        # confirmed but contradicting the prediction -> dispute, not observed
        led3 = lg.EffectLedger()
        r = led3.record_transition(PRE, "toggle", FALSE, predicted_delta=TRUE, confirmed=True)
        self.assertTrue(r["contradiction"])
        self.assertNotEqual(led3.predict(PRE, "toggle", delta=FALSE)["status"], "observed")


class DisputeBackoffTests(unittest.TestCase):
    def test_contradiction_opens_dispute_and_backoff_counter(self):
        led = lg.EffectLedger()
        led.record_transition(PRE, "toggle", TRUE, predicted_delta=TRUE)
        self.assertEqual(led.disputes, [])
        r = led.record_transition(PRE, "toggle", FALSE, predicted_delta=TRUE)
        self.assertTrue(r["contradiction"])
        self.assertEqual(r["prediction_before"]["predicted_delta"], "chkagree=true")
        self.assertEqual(len(led.disputes), 1)
        d = led.disputes[0]
        self.assertEqual((d.role, d.verb, d.predicted, d.observed), ("checkbox", "toggle", "chkagree=true", "chkagree=false"))
        self.assertEqual(d.count, 1)
        self.assertEqual(d.counter_key, "checkbox|toggle")
        self.assertEqual(d.automation_id, "agree")
        ac = led.auto_counters[("agree", "toggle")]
        self.assertEqual((ac.successes, ac.failures, ac.total), (1, 1, 2))
        c = led.counters[("checkbox", "toggle")]
        self.assertEqual((c.successes, c.failures, c.total), (1, 1, 2))
        # disputed status for that contract (posterior mean 0.5)
        self.assertEqual(led.predict(PRE, "toggle", delta=TRUE)["status"], "disputed")
        # repeated contradiction increments the same dispute record
        led.record_transition(PRE, "toggle", FALSE, predicted_delta=TRUE)
        self.assertEqual(len(led.disputes), 1)
        self.assertEqual(led.disputes[0].count, 2)
        self.assertEqual(led.posterior("checkbox", "toggle", delta=TRUE).to_dict(), {"alpha": 2.0, "beta": 3.0, "mean": 0.4, "samples": 3})

    def test_automation_id_backoff_refines_role_posterior(self):
        led = lg.EffectLedger()
        agree = {"role": "checkbox", "automation_id": "agree"}
        news = {"role": "checkbox", "automation_id": "newsletter"}
        for _ in range(3):
            led.record_transition(agree, "toggle", TRUE, predicted_delta=TRUE)
        led.record_transition(news, "toggle", TRUE, predicted_delta=TRUE)
        r = led.record_transition(news, "toggle", FALSE, predicted_delta=TRUE)
        self.assertTrue(r["contradiction"])
        # role-level outcomes for the TRUE contract: 4 hits, 1 miss
        self.assertEqual(led.posterior("checkbox", "toggle", delta=TRUE).to_dict(), {"alpha": 5.0, "beta": 2.0, "mean": 0.714286, "samples": 5})
        # automation 'agree' has no failures: its own counter refines the estimate back up
        agree_post = led.posterior("checkbox", "toggle", automation_id="agree", delta=TRUE)
        self.assertEqual((agree_post.alpha, agree_post.beta), (4.0, 1.0))
        self.assertGreater(agree_post.mean, lg.DEFAULT_SUPPORT_THRESHOLD)
        # automation 'newsletter': 1 hit, 1 miss
        news_post = led.posterior("checkbox", "toggle", automation_id="newsletter", delta=TRUE)
        self.assertEqual((news_post.alpha, news_post.beta), (2.0, 2.0))
        # the backoff counter per automation id holds only that id's outcomes
        self.assertEqual(led._auto_outcomes[("agree", "toggle", "chkagree=true")], [3, 0])
        self.assertEqual(led._auto_outcomes[("newsletter", "toggle", "chkagree=true")], [1, 1])
        self.assertEqual(led.auto_counters[("newsletter", "toggle")].failures, 1)
        self.assertEqual(led.auto_counters[("agree", "toggle")].failures, 0)
        # prediction with automation_id uses the refined automation-specific outcomes
        pa = led.predict(agree, "toggle")["posterior"]
        pn = led.predict(news, "toggle")["posterior"]
        self.assertNotEqual(pa, pn)
        self.assertGreater(pa["alpha"], pn["alpha"])
        # role-level status stays disputed (failures exist for the role contract)
        self.assertEqual(led.predict({"role": "checkbox"}, "toggle")["status"], "disputed")

    def test_unknown_observation_never_contradicts(self):
        led = lg.EffectLedger()
        led.record_transition(PRE, "toggle", TRUE, predicted_delta=TRUE)
        r = led.record_transition(PRE, "toggle", None, predicted_delta=TRUE)
        self.assertFalse(r["contradiction"])
        self.assertEqual(led.disputes, [])
        self.assertEqual(led.posterior("checkbox", "toggle", delta=TRUE).to_dict()["alpha"], 2.0)

    def test_predict_before_any_observation(self):
        led = lg.EffectLedger()
        p = led.predict({"role": "button", "automation_id": "Save"}, "invoke")
        self.assertEqual(p["role"], "button")
        self.assertEqual(p["predicted_delta"], None)
        self.assertEqual(p["status"], "predicted")
        self.assertEqual(p["posterior"]["alpha"], 1.0)
        # first observation with no expectation is never a contradiction; running prediction appears after
        r = led.record_transition({"role": "button", "automation_id": "Save"}, "invoke", {"saved": True})
        self.assertFalse(r["contradiction"])
        self.assertEqual(led.predict({"role": "button", "automation_id": "Save"}, "invoke")["predicted_delta"], "saved=true")
        r2 = led.record_transition({"role": "button", "automation_id": "Save"}, "invoke", {"saved": False})
        self.assertTrue(r2["contradiction"])

    def test_resolve_dispute_is_audit_only(self):
        led = lg.EffectLedger()
        led.record_transition(PRE, "toggle", TRUE, predicted_delta=TRUE)
        led.record_transition(PRE, "toggle", FALSE, predicted_delta=TRUE)
        d = led.resolve_dispute(0, by="human")
        self.assertEqual(d["resolved_by"], "human")
        self.assertEqual(led.predict(PRE, "toggle", delta=TRUE)["status"], "disputed")  # status unchanged
        self.assertEqual(len(led.disputes_for("checkbox", "toggle")), 1)


class EceTests(unittest.TestCase):
    def test_ece_perfect_calibration_is_zero(self):
        r = lg.ece([0.99] * 10, [True] * 10, bins=3)
        self.assertEqual(r["n"], 10)
        self.assertAlmostEqual(r["ece"], 0.01, places=6)
        r2 = lg.ece([1.0] * 10 + [0.0] * 10, [True] * 10 + [False] * 10, bins=2)
        self.assertAlmostEqual(r2["ece"], 0.0, places=6)
        self.assertEqual([b["n"] for b in r2["reliability"]], [10, 10])

    def test_ece_bad_calibration_is_large(self):
        r = lg.ece([0.95] * 10, [False] * 10, bins=3)
        self.assertAlmostEqual(r["ece"], 0.95, places=6)
        self.assertEqual([b["n"] for b in r["reliability"]], [0, 0, 10])
        r2 = lg.ece([0.1] * 10, [True] * 10, bins=3)
        self.assertAlmostEqual(r2["ece"], 0.9, places=6)

    def test_ece_bins_and_boundaries(self):
        r = lg.ece([0.2, 0.5, 0.8], [True, False, True], bins=2)
        self.assertEqual([b["n"] for b in r["reliability"]], [1, 2])
        self.assertAlmostEqual(r["reliability"][0]["accuracy"], 1.0)
        self.assertAlmostEqual(r["reliability"][1]["accuracy"], 0.5)
        # boundary: [lo, hi) except last bin closed at 1.0
        r2 = lg.ece([0.0, 0.5, 1.0], [False, True, True], bins=2)
        self.assertEqual([b["n"] for b in r2["reliability"]], [1, 2])
        self.assertAlmostEqual(r2["reliability"][0]["confidence"], 0.0)
        self.assertAlmostEqual(r2["reliability"][1]["confidence"], 0.75)
        # bin0: conf 0.0 vs acc 0.0; bin1: conf 0.75 vs acc 1.0, weight 2/3 -> ECE 0.166667
        self.assertAlmostEqual(r2["ece"], round((2 / 3) * 0.25, 6))
        r3 = lg.ece([0.34, 0.67], [True, False], bins=3)
        self.assertEqual([b["n"] for b in r3["reliability"]], [0, 1, 1])

    def test_ece_edge_cases_and_errors(self):
        self.assertEqual(lg.ece([], [], bins=3), {"ece": None, "n": 0, "bins": 3, "reliability": []})
        with self.assertRaises(ValueError):
            lg.ece([0.5], [True, False])
        with self.assertRaises(ValueError):
            lg.ece([0.5], [True], bins=0)
        r = lg.ece([-1.0, 2.0], [False, True], bins=2)
        self.assertEqual(r["n"], 2)
        self.assertEqual(r["reliability"][0]["n"], 1)

    def test_ece_on_fixture_ghost_transitions(self):
        transitions = fx.ghost_transitions()
        self.assertEqual(len(transitions), 20)
        predicted = demo.learned_toggle_delta(transitions)
        self.assertEqual(predicted, {"chkAgree": False})
        for bins in (2, 3):
            r = lg.ece([0.9] * 20, [lg.success_label(predicted, t["post"]) for t in transitions], bins=bins)
            self.assertEqual(r["n"], 20)
            self.assertEqual(sum(b["n"] for b in r["reliability"]), 20)
            # 10 right, 10 wrong at confidence 0.9 -> ECE 0.4
            self.assertAlmostEqual(r["ece"], 0.4, places=6)


class DemoTests(unittest.TestCase):
    def test_demo_json_and_cli(self):
        out = demo.run(20)
        self.assertTrue(out["synthetic"])
        self.assertEqual(out["transitions"], 20)
        # learned contract = most frequent verified post-delta (chkAgree false; 10 hits / 10 misses)
        self.assertEqual(out["contract"]["posterior"], {"alpha": 11.0, "beta": 11.0, "mean": 0.5, "samples": 20})
        self.assertEqual(out["contract"]["status"], "disputed")
        # one dispute record per (role, verb, predicted delta); the demo's fixed contract repeats it 10 times
        self.assertEqual(out["disputes"], 1)
        self.assertEqual(out["ece_2bin"]["n"], 20)
        self.assertEqual(out["ece_3bin"]["n"], 20)
        # the posterior confidence 0.5 exactly equals the observed hit rate 10/20 -> well calibrated ECE 0
        self.assertAlmostEqual(out["ece_2bin"]["ece"], 0.0, places=6)
        self.assertAlmostEqual(out["ece_3bin"]["ece"], 0.0, places=6)
        self.assertEqual([b["n"] for b in out["ece_2bin"]["reliability"]], [0, 20])
        self.assertAlmostEqual(out["ece_2bin"]["reliability"][1]["confidence"], 0.5)
        self.assertAlmostEqual(out["ece_2bin"]["reliability"][1]["accuracy"], 0.5)
        self.assertIn("H-AV5 not claimed", out["note"])
        json.dumps(out)
        proc = subprocess.run([sys.executable, "-B", str(ROOT / "tools" / "av_ledger_demo.py")], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr[-300:])
        cli = json.loads(proc.stdout)
        self.assertEqual(cli["contract"], out["contract"])
        self.assertEqual(cli["ece_2bin"], out["ece_2bin"])

    def test_ledger_serialisation_is_deterministic(self):
        a, b = lg.EffectLedger(), lg.EffectLedger()
        for led in (a, b):
            led.record_transition(PRE, "toggle", TRUE, predicted_delta=TRUE)
            led.record_transition(PRE, "toggle", FALSE, predicted_delta=TRUE)
        self.assertEqual(a.serialise(), b.serialise())
        self.assertEqual(a.sha256(), b.sha256())
        self.assertEqual(len(a.sha256()), 64)
        s = json.loads(a.serialise())
        self.assertEqual(s["schema"], "agentview.effect-ledger.v1")
        self.assertEqual(s["counters"][0]["successes"], 1)
        self.assertEqual(s["counters"][0]["failures"], 1)
        self.assertEqual(len(s["disputes"]), 1)

    def test_support_threshold_validation_and_parameter(self):
        with self.assertRaises(ValueError):
            lg.EffectLedger(support_threshold=0)
        with self.assertRaises(ValueError):
            lg.EffectLedger(support_threshold=1.5)
        led = lg.EffectLedger(support_threshold=0.95)
        for _ in range(5):
            led.record_transition(PRE, "toggle", TRUE, predicted_delta=TRUE)
        # mean 6/7 = 0.857 < 0.95 -> only supported in the loose default, predicted here
        self.assertEqual(led.predict(PRE, "toggle", delta=TRUE)["status"], "predicted")


if __name__ == "__main__":
    unittest.main()
