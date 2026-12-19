"""T-514: isolated temp-board/assignments regression for subagent_pulse stale-claim release -> reassign.

No live board, no DSH subagent calls, no network. Mirrors the 2026-12-19 incident:
all executors looked busy with stale claims; released claims must become claimable
again by the same or another executor (claim_next taken-set fix e9264852).
"""
from __future__ import annotations
import json, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))


class PulseStaleReclaim(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(prefix="t514-")
        self.addCleanup(self.td.cleanup)
        self.dir = Path(self.td.name)
        self.board = self.dir / "board.json"
        self.assign = self.dir / "assignments.jsonl"
        self.execs = self.dir / "executors.json"
        now = "2026-12-19T20:20:16Z"
        tasks = [self.mk("T-951", "code", "claimed", "executor-code", "2026-12-19T17:10:00Z"),
                 self.mk("T-952", "code", "open", None, None),
                 self.mk("T-953", "ui", "open", None, None),
                 self.mk("T-954", "research", "open", None, None)]
        self.board.write_text(json.dumps({"schema": "herness.tasks.v1", "updated_at": now, "tasks": tasks}, ensure_ascii=False), encoding="utf-8")
        self.execs.write_text(json.dumps({"schema": "herness.executors.v1", "executors": [
               {"name": "executor-code", "families": ["code"], "provider": "p", "model": "m"},
               {"name": "executor-ui", "families": ["ui"], "provider": "p", "model": "m"},
               {"name": "executor-research", "families": ["research", "security"], "provider": "p", "model": "m"}]}), encoding="utf-8")
        old = {"event": "claimed", "assignment_id": "A-OLD", "task_id": "T-951", "executor": "executor-code", "claimed_at": "2026-12-19T17:10:00Z", "family": "code", "prompt": "old"}
        self.assign.write_text(json.dumps(old) + "\n", encoding="utf-8")

    @staticmethod
    def mk(tid, kind, status, owner, claimed):
        kind_valid = "research" if kind == "research" else ("build" if kind == "ui" else "fix")
        title = "ui panel regression "+tid if kind=="ui" else (f"{kind} regression task {tid}" if kind=="research" else f"regression task code {tid}")
        return {"id": tid, "title": title, "kind": kind_valid, "goal": title+" acceptance tests", "acceptance": "tests", "status": status, "owner": owner, "claimed_at": claimed, "impact": 5 if status == "claimed" else 3, "cost": "S", "tie": 0, "created_at": "2026-12-19T12:00:00Z", "ui_impact": "no", "ui_note": "no ui", "agent_impact": "no", "agent_note": "не влияет", "blocked_by": [], "auto": True}

    def test_stale_release_then_fresh_assignment_and_idempotent(self):
        cmd = [sys.executable, "-B", str(ROOT / "bin/subagent_pulse.py"), "--all", "--json",
               "--board", str(self.board), "--executors", str(self.execs), "--assignments", str(self.assign),
               "--release-stale", "3600"]
        p = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr[-500:])
        data = json.loads(p.stdout)
        assigned = {x["executor"]: x["task_id"] for x in data.get("executors", []) if x.get("assigned")}
        # stale T-951 released back to open, then code gets an eligible code task (T-951 or T-952), ui T-953, research T-954
        self.assertTrue(data.get("released"), data)
        self.assertIn("executor-code", assigned)
        self.assertIn(assigned["executor-code"], ("T-951", "T-952"), assigned)
        self.assertEqual(assigned.get("executor-ui"), "T-953")
        self.assertEqual(assigned.get("executor-research"), "T-954")
        # second pulse: all busy now, no duplicate assignment
        p2 = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(p2.returncode, 0, p2.stderr[-300:])
        d2 = json.loads(p2.stdout)
        self.assertFalse([x for x in d2.get("executors", []) if x.get("assigned")], d2)
        lines = [json.loads(x) for x in self.assign.read_text(encoding="utf-8").splitlines() if x.strip()]
        fresh = [x for x in lines if x.get("task_id") in ("T-951", "T-952", "T-953", "T-954") and x.get("event") == "claimed" and x.get("claimed_at") != "2026-12-19T17:10:00Z"]
        self.assertGreaterEqual(len(fresh), 3, fresh)
        self.assertEqual(len({(x["executor"], x["task_id"]) for x in fresh}), len(fresh))


if __name__ == "__main__":
    unittest.main(verbosity=2)
