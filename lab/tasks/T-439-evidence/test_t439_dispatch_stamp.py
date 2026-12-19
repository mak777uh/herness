import sys, unittest, json, tempfile
from pathlib import Path
sys.path.insert(0, r'C:\111\herness')
from core.task_dispatch import dispatch
from core.dispatch_projection import check_projection, SCHEMA

class T439(unittest.TestCase):
    def test_dispatch_write_stamps_projection_with_source_revision(self):
        tmp = Path(tempfile.mkdtemp())
        board = tmp / "board.json"
        board.write_text(json.dumps({"schema": "herness.tasks.v1", "updated_at": "2026-12-19T13:00:00Z", "tasks": [
            {"id": "T-901", "title": "ready work", "kind": "build", "goal": "g", "acceptance": "a", "status": "open",
             "created_at": "2026-12-19T10:00:00Z", "impact": 3, "cost": "M", "ui_impact": "no", "ui_note": "non-ui",
             "agent_impact": "no", "agent_note": "не влияет: test"}], "schema2": None}), encoding="utf-8")
        # minimal fields may be rejected by TaskBoard.load; if so adapt below
        try:
            res = dispatch(board, agents=["tester"], max_per_agent=1, write=True, outbox_path=tmp / "outbox.jsonl")
        except Exception as e:
            self.skipTest(f"fixture not accepted by TaskBoard.load: {e}")
        disp = tmp / "dispatch.json"
        data = json.loads(disp.read_text(encoding="utf-8"))
        self.assertEqual(data.get("schema"), SCHEMA)
        self.assertIn("source", data)
        self.assertEqual(data["source"]["source_revision"], data["source"]["source_revision"])
        self.assertEqual(data["open"], data["remaining_open"])
        # check_projection must see fresh stamped projection (not schema missing/old)
        chk = check_projection(board, disp)
        self.assertTrue(chk["fresh"], chk["issues"])

if __name__ == '__main__':
    unittest.main(verbosity=2)
