#!/usr/bin/env python3
"""T-436 slice N-PY-20: private planner does not inherit caller frame board_path."""
import inspect, sys, unittest, tempfile, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from core.task_dispatch import _plan_assignments, dispatch
from core.task_protocol import TaskBoard

class T436Planner(unittest.TestCase):
    def test_no_inspect_stack_in_planner_and_explicit_board_path(self):
        src=inspect.getsource(_plan_assignments)
        self.assertNotIn("inspect.stack", src)
        self.assertIn("board_path", inspect.signature(_plan_assignments).parameters)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"board.json"
            p.write_text(json.dumps({"schema":"herness.tasks.v1","schema_version":1,"revision":1,"updated_at":"2026-12-19T12:00:00Z","updated_by":"lead","tasks":[{"id":"T-998","title":"ui button test","kind":"build","goal":"ui test","acceptance":"test","status":"open","impact":3,"cost":"S","tie":1,"created_at":"2026-12-19T12:00:00Z","ui_impact":"yes","ui_note":"test"}]}), encoding="utf-8")
            b=TaskBoard.load(p)
            # private planner must not inspect the caller frame: board_path is explicit.
            # default None means operator env/marker can apply (herness-dev is quota-blocked here),
            # while explicit temp board_path stays isolated from the real-board marker.
            rows0=_plan_assignments(b,["herness-dev"],1)
            self.assertEqual(rows0, [])  # operator env/marker applies only when explicitly default(None)
            rows=_plan_assignments(b,["herness-dev"],1,board_path=p)
            self.assertEqual(len(rows),1)
            # reload fresh board for second independent assertion
            b2=TaskBoard.load(p)
            rows2=_plan_assignments(b2,["executor-regression"],1,board_path=p)
            self.assertEqual(len(rows2),1)

if __name__=="__main__":
    unittest.main()
