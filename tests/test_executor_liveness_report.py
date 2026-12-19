"""Tests for read-only liveness report CLI (temp fixtures; no live board mutation)."""
from __future__ import annotations
import json, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(prefix="t-live-"); self.addCleanup(self.td.cleanup)
        self.dir = Path(self.td.name)
        self.board = self.dir / "board.json"; self.attempts = self.dir / "attempts.jsonl"; self.assign = self.dir / "assignments.jsonl"
        tasks = [
            {"id":"T-1","title":"backend task","kind":"fix","goal":"g","acceptance":"a","status":"claimed","owner":"executor-code","claimed_at":"2026-12-19T21:50:00Z","impact":3,"cost":"S","tie":0,"created_at":"2026-12-19T12:00:00Z","ui_impact":"no","ui_note":"no ui","agent_impact":"no","agent_note":"не влияет","blocked_by":[],"auto":True},
            {"id":"T-2","title":"ui panel","kind":"build","goal":"g","acceptance":"a","status":"claimed","owner":"executor-ui","claimed_at":"2026-12-19T19:00:00Z","impact":3,"cost":"S","tie":0,"created_at":"2026-12-19T12:00:00Z","ui_impact":"yes","ui_note":"ui","agent_impact":"no","agent_note":"не влияет","blocked_by":[],"auto":True},
        ]
        self.board.write_text(json.dumps({"schema":"herness.tasks.v1","updated_at":"2026-12-19T21:50:00Z","tasks":tasks}, ensure_ascii=False), encoding="utf-8")
        self.attempts.write_text(json.dumps({"task_id":"T-1","owner":"executor-code","at":"2026-12-19T21:58:00Z","outcome":"running"})+"\n", encoding="utf-8")
        self.assign.write_text(json.dumps({"event":"closed","task_id":"T-2","executor":"executor-ui","closed_at":"2026-12-19T20:00:00Z"})+"\n", encoding="utf-8")

    def test_report_json_counts_and_exit(self):
        p = subprocess.run([sys.executable, "-B", str(ROOT/"bin/executor_liveness_report.py"), "--board", str(self.board), "--attempts", str(self.attempts), "--assignments", str(self.assign), "--now", "2026-12-19T22:00:00Z", "--json"], capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(p.returncode, 1, p.stderr)  # one dead T-2 -> non-zero
        d = json.loads(p.stdout)
        self.assertEqual(d["counts"], {"active":1,"dead":1,"claimed_total":2})
        by = {x["task_id"]: x for x in d["claims"]}
        self.assertEqual(by["T-1"]["liveness"], "active"); self.assertEqual(by["T-2"]["liveness"], "dead")
        self.assertEqual(json.dumps(json.loads(self.board.read_text(encoding="utf-8"))["tasks"], separators=(",", ":")).count('"status":"claimed"'), 2)

    def test_all_active_exits_zero(self):
        self.attempts.write_text(self.attempts.read_text(encoding="utf-8") + json.dumps({"task_id":"T-2","owner":"executor-ui","at":"2026-12-19T21:59:00Z","outcome":"running"})+"\n", encoding="utf-8")
        p = subprocess.run([sys.executable, "-B", str(ROOT/"bin/executor_liveness_report.py"), "--board", str(self.board), "--attempts", str(self.attempts), "--assignments", str(self.assign), "--now", "2026-12-19T22:00:00Z", "--json"], capture_output=True, text=True, encoding="utf-8", timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)["counts"]["active"], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
