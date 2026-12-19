"""T-497: TaskBoard revision/CAS + advisory writeScopes (DSH agent-team.md principles)."""
from __future__ import annotations
import sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from core.task_protocol import Task, TaskBoard, TaskBoardConflict, TaskProtocolError


def mk(tid="T-997"):
    return Task(id=tid, title="rev test", kind="build", goal="g", acceptance="a", impact=3, cost="S",
                tie=0, ui_impact="no", ui_note="backend test", agent_impact="no", agent_note="не влияет: unit test only")


class T497(unittest.TestCase):
    def test_revision_defaults_zero_and_roundtrip(self):
        b = TaskBoard(tasks=[mk()])
        self.assertEqual(b.task("T-997").revision, 0)
        self.assertNotIn("revision", b.task("T-997").as_dict())
        d = b.as_dict(); b2 = TaskBoard.from_dict(d)
        self.assertEqual(b2.task("T-997").revision, 0)

    def test_claim_and_finish_increment_revision(self):
        b = TaskBoard(tasks=[mk()])
        b.claim("T-997", "executor-code")
        self.assertEqual(b.task("T-997").revision, 1)
        b.finish("T-997", "executor-code", {"verdict": "FAIL", "evidence": [{"kind": "report", "ref": "r.md"}], "limitations": "x", "reason": "y"})
        self.assertEqual(b.task("T-997").revision, 2)
        self.assertIn("revision", b.task("T-997").as_dict())

    def test_cas_mismatch_rejected_and_no_mutation(self):
        b = TaskBoard(tasks=[mk()])
        with self.assertRaises(TaskBoardConflict):
            b.update_task("T-997", expected_revision=5, updater=lambda t: setattr(t, "title", "new"))
        self.assertEqual(b.task("T-997").title, "rev test")
        t = b.update_task("T-997", expected_revision=0, updater=lambda t: setattr(t, "title", "new"))
        self.assertEqual(t.title, "new"); self.assertEqual(t.revision, 1)
        with self.assertRaises(TaskBoardConflict):
            b.update_task("T-997", expected_revision=0, updater=lambda t: setattr(t, "title", "stale"))
        self.assertEqual(b.task("T-997").title, "new")

    def test_invalid_updater_rolls_back_revision(self):
        b = TaskBoard(tasks=[mk()])
        with self.assertRaises(Exception):
            b.update_task("T-997", expected_revision=0, updater=lambda t: setattr(t, "impact", 99))
        self.assertEqual(b.task("T-997").revision, 0); self.assertEqual(b.task("T-997").impact, 3)

    def test_write_scopes_advisory_normalize(self):
        b = TaskBoard(tasks=[mk()])
        t = b.set_write_scopes("T-997", ["./src/a, b".replace(", ", "/"), "tests\\x"], expected_revision=0)
        self.assertEqual(t.write_scopes, ("src/a/b", "tests/x")); self.assertEqual(t.revision, 1)
        self.assertEqual(TaskBoard.from_dict(b.as_dict()).task("T-997").write_scopes, ("src/a/b", "tests/x"))
        with self.assertRaises(TaskProtocolError):
            b.set_write_scopes("T-997", ["../etc"], expected_revision=1)
        with self.assertRaises(TaskProtocolError):
            b.set_write_scopes("T-997", ["/abs"], expected_revision=1)

    def test_revision_negative_rejected(self):
        t = mk(); t.revision = -1
        with self.assertRaises(TaskProtocolError):
            t.validate()


    def test_auto_flag_serialization_and_eligibility(self):
        from bin.subagent_executor import eligible
        t = mk("T-996"); t.auto = False
        t.validate()
        self.assertIn("auto", t.as_dict()); self.assertIs(t.as_dict()["auto"], False)
        self.assertEqual(TaskBoard.from_dict(TaskBoard(tasks=[t]).as_dict()).task("T-996").auto, False)
        ok, why = eligible(t, done_ids=set()); self.assertFalse(ok); self.assertEqual(why, "auto:manual_only")
        t.auto = True; t.status = "open"
        b = TaskBoard(tasks=[t])
        ok, why = eligible(t, done_ids=set()); self.assertTrue(ok, why)


if __name__ == "__main__":
    unittest.main(verbosity=2)
