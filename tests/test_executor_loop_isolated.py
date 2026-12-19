"""Round 31: isolated unit tests for bin/executor_loop.one_pass (no live board, no real pulse subprocess).

Monkeypatch module paths to temp dir and run_pulse to a stub result; verifies:
  - closed assignment events are detected once (state remembers keys -> no duplicate closed);
  - outbox receives loop_pass with assigned count;
  - queue_starved event emitted when idle executor has no eligible task;
  - state file written with last_pass; all temp files only.
"""
from __future__ import annotations
import json, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from bin import executor_loop as loop


class LoopIsolated(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(prefix="loop31-"); self.addCleanup(self.td.cleanup)
        d = Path(self.td.name)
        self._orig = (loop.OUTBOX, loop.STATE, loop.ASSIGN, loop.run_pulse)
        loop.OUTBOX = d / "outbox.jsonl"; loop.STATE = d / "state.json"; loop.ASSIGN = d / "assign.jsonl"
        self.d = d

    def tearDown(self):
        loop.OUTBOX, loop.STATE, loop.ASSIGN, loop.run_pulse = self._orig

    def test_closed_detected_once_and_state_written(self):
        loop.ASSIGN.write_text(json.dumps({"event":"closed","task_id":"T-1","executor":"executor-code","closed_at":"2026-12-20T00:00:00Z","verdict":"PASS"})+"\n", encoding="utf-8")
        loop.run_pulse = lambda release_stale=0: ({"executors":[{"executor":"executor-code","assigned":False,"reason":"busy"}]}, None)
        r = loop.one_pass()
        self.assertTrue(r["ok"]); self.assertEqual([x["task_id"] for x in r["closed"]], ["T-1"]); self.assertEqual(r["assigned"], [])
        state = json.loads(loop.STATE.read_text(encoding="utf-8")); self.assertIn("executor-code:T-1:2026-12-20T00:00:00Z", state["closed"])
        events = [json.loads(x) for x in loop.OUTBOX.read_text(encoding="utf-8").splitlines() if x.strip()]
        self.assertEqual(events[-1]["event"], "loop_pass"); self.assertEqual(events[-1]["assigned"], 0)
        # running second pass with state: same closed not re-reported
        r2 = loop.one_pass(); self.assertEqual(r2["closed"], [])

    def test_queue_starved_event_when_idle_and_empty(self):
        loop.run_pulse = lambda release_stale=0: ({"executors":[{"executor":"executor-research","assigned":False,"reason":"no_eligible_task"},{"executor":"executor-code","assigned":False,"reason":"busy"}]}, None)
        r = loop.one_pass(); self.assertTrue(r["ok"])
        events = [json.loads(x) for x in loop.OUTBOX.read_text(encoding="utf-8").splitlines() if x.strip()]
        starved = [e for e in events if e["event"] == "queue_starved"]
        self.assertEqual(len(starved), 1); self.assertEqual(starved[0]["idle_executors"], ["executor-research"])

    def test_pulse_error_returns_not_ok_and_outbox_error(self):
        loop.run_pulse = lambda release_stale=0: (None, "boom")
        r = loop.one_pass(); self.assertFalse(r["ok"]); self.assertIn("boom", r["error"])
        events = [json.loads(x) for x in loop.OUTBOX.read_text(encoding="utf-8").splitlines() if x.strip()]
        self.assertEqual(events[-1]["event"], "pulse_error")

    def test_run_pulse_passes_release_stale_flag_only_when_positive(self):
        seen = []
        class R:  # subprocess result stub
            returncode = 0; stdout = '{"executors":[]}'; stderr = ''
        def fake_run(cmd, **kw):
            seen.append(cmd); return R()
        orig_sub = loop.subprocess.run; orig_py = loop.PY
        loop.subprocess.run = fake_run
        try:
            res, err = loop.run_pulse(3600)
            self.assertIsNone(err); self.assertIsNotNone(res)
            self.assertIn("--release-stale", seen[0]); self.assertEqual(seen[0][-2:], ["--release-stale", "3600"])
            loop.run_pulse(0)
            self.assertNotIn("--release-stale", seen[1])
        finally:
            loop.subprocess.run = orig_sub

    def test_one_pass_forwards_release_stale(self):
        got = []
        def stub(release_stale=0):
            got.append(release_stale); return ({"executors":[]}, None)
        loop.run_pulse = stub
        r = loop.one_pass(release_stale=1800)
        self.assertTrue(r["ok"]); self.assertEqual(got[-1], 1800)


if __name__ == "__main__":
    unittest.main(verbosity=2)
