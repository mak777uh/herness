import sys, unittest, tempfile, json
from pathlib import Path
sys.path.insert(0, r'C:\111\herness')
from core.board_resolver import resolve_blockers, load_archive_tasks, declared_executors, executor_allowed, skipped_agent_reason

class T441(unittest.TestCase):
    def test_resolver_active_done_satisfies_blocked_dependency(self):
        task = {"id": "T-2", "blocked_by": ["T-1"]}
        active = [{"id": "T-1", "status": "done", "verdict": "PASS"}, {"id": "T-2", "status": "open"}]
        r = resolve_blockers(task, active, [])
        self.assertTrue(r["blocked"] is False); self.assertEqual(r["unresolved"], []); self.assertEqual(r["satisfied"], ["T-1"])

    def test_resolver_archive_closed_pass_counts_satisfied(self):
        task = {"id": "T-9", "blocked_by": ["T-8", "T-7"]}
        archived = [{"id": "T-8", "status": "accepted", "verdict": "PASS"}, {"id": "T-7", "status": "blocked"}]
        r = resolve_blockers(task, [], archived)
        self.assertIn("T-8", r["satisfied"]); self.assertIn("T-7", r["unresolved"])
        self.assertEqual(r["detail"]["T-8"]["where"], "archive"); self.assertTrue(r["detail"]["T-8"]["satisfied"])
        self.assertTrue(r["blocked"])

    def test_missing_and_active_blocked_stay_unresolved(self):
        r = resolve_blockers({"id": "T-3", "blocked_by": ["T-404", "T-5"]}, [{"id": "T-5", "status": "blocked"}], [])
        self.assertEqual(set(r["unresolved"]), {"T-404", "T-5"}); self.assertEqual(r["detail"]["T-404"]["status"], "missing")

    def test_load_archive_tasks_reads_files(self):
        tmp = Path(tempfile.mkdtemp()); (tmp / "a.json").write_text(json.dumps({"tasks": [{"id": "T-1", "status": "accepted"}]}), encoding="utf-8")
        (tmp / "b.json").write_text(json.dumps([{"id": "T-2", "status": "done"}]), encoding="utf-8")
        (tmp / "broken.json").write_text("{bad", encoding="utf-8")
        ids = sorted(t["id"] for t in load_archive_tasks(tmp))
        self.assertEqual(ids, ["T-1", "T-2"])

    def test_declared_executors_include_configured_names(self):
        tmp = Path(tempfile.mkdtemp()); p = tmp / "executors.json"
        p.write_text(json.dumps({"executors": [{"name": "executor-code"}, {"name": "executor-ui"}, {"name": "executor-research"}]}), encoding="utf-8")
        names = declared_executors(p)
        for n in ("executor-code", "executor-ui", "executor-research", "herness-dev", "room-ui"):
            self.assertIn(n, names)
        self.assertTrue(executor_allowed("executor-research", p)); self.assertFalse(executor_allowed("stranger", p))

    def test_skipped_agent_reasons_structured(self):
        allowed = ["executor-code", "executor-ui", "executor-research"]
        self.assertEqual(skipped_agent_reason("stranger", allowed=allowed)["reason"], "unknown")
        self.assertEqual(skipped_agent_reason("executor-code", allowed=allowed, disabled=["executor-code"])["reason"], "disabled")
        q = skipped_agent_reason("executor-ui", allowed=allowed, quota_blocked="max_per_agent reached")
        self.assertEqual(q["reason"], "quota"); self.assertIn("max_per_agent", q["detail"])
        self.assertIsNone(skipped_agent_reason("executor-ui", allowed=allowed))

if __name__ == '__main__':
    unittest.main(verbosity=2)
