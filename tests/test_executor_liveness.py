"""Tests for pure executor liveness classifier (claim != execution; OLD-001 shared-state caution)."""
from __future__ import annotations
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from core import executor_liveness as el

NOW = "2026-12-19T22:00:00Z"


class T(unittest.TestCase):
    def test_claim_without_observations_is_dead(self):
        v = el.classify_claim(task_id="T-1", status="claimed", owner="executor-code", claimed_at="2026-12-19T21:59:00Z", observations=[], now=NOW)
        self.assertEqual(v.liveness, "dead"); self.assertIn("claim is not proof", v.reason); self.assertIsNone(v.last_observation)

    def test_fresh_observation_active_and_stale_dead(self):
        v = el.classify_claim(task_id="T-1", status="claimed", owner="executor-code", claimed_at="2026-12-19T21:00:00Z", observations=["2026-12-19T21:50:00Z"], now=NOW)
        self.assertEqual(v.liveness, "active"); self.assertEqual(v.age_seconds, 600.0)
        v2 = el.classify_claim(task_id="T-1", status="claimed", owner="executor-code", claimed_at="2026-12-19T19:00:00Z", observations=["2026-12-19T20:00:00Z"], now=NOW)
        self.assertEqual(v2.liveness, "dead"); self.assertEqual(v2.reason, "last_observation_stale")

    def test_non_active_status_idle(self):
        v = el.classify_claim(task_id="T-2", status="open", owner=None, claimed_at=None, observations=[], now=NOW)
        self.assertEqual(v.liveness, "idle"); self.assertEqual(v.reason, "not_claimed")

    def test_invalid_inputs_degrade_safely(self):
        self.assertEqual(el.classify_claim(task_id="T-3", status="claimed", owner="x", claimed_at=None, observations=["garbage"], now=NOW).liveness, "dead")
        self.assertEqual(el.classify_claim(task_id="T-3", status="claimed", owner="x", claimed_at=None, observations=[], now="bad").reason, "invalid_now")

    def test_summarize_claims(self):
        class Tk:
            def __init__(self, i, s, o=None): self.id=i; self.status=s; self.owner=o; self.claimed_at="2026-12-19T21:00:00Z"
        tasks=[Tk("T-1","claimed","executor-code"),Tk("T-2","claimed","executor-ui"),Tk("T-3","open")]
        s=el.summarize_claims(tasks, observations_by_task={"T-1":["2026-12-19T21:59:00Z"]}, now=NOW)
        self.assertEqual(s["counts"], {"active":1,"dead":1,"claimed_total":2})
        self.assertEqual([c["task_id"] for c in s["claims"]], ["T-1","T-2"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
