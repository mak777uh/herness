import sys, unittest, json, tempfile
from pathlib import Path
sys.path.insert(0, r'C:\111\herness')
from core.reconcile import reconcile, SCHEMA

def write(p, obj, jsonl=False):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text((("\n".join(json.dumps(x) for x in obj)) + "\n") if jsonl else json.dumps(obj), encoding="utf-8")

def board(tasks, updated="2026-12-19T13:00:00Z"):
    return {"schema": "herness.tasks.v1", "updated_at": updated, "tasks": tasks}

def task(i, status="open"):
    return {"id": i, "title": "t", "kind": "build", "goal": "g", "acceptance": "a", "status": status, "created_at": "2026-12-19T10:00:00Z", "ui_impact": "no", "ui_note": "n", "agent_impact": "no", "agent_note": "x"}

class T443(unittest.TestCase):
    def test_clean_state_with_fresh_dispatch_no_issues(self):
        tmp = Path(tempfile.mkdtemp()); d = tmp / "tasks"; d.mkdir()
        write(d / "board.json", board([task("T-1"), task("T-2", "done")], updated="2026-12-19T13:00:00Z"))
        write(d / "archive" / "a.json", {"tasks": [task("T-10", "accepted")]})
        write(d / "questions.jsonl", [{"id": "q1", "task_id": "T-1"}], jsonl=True)
        write(d / "legacy-map.json", {"items": {"task-5": {"task_id": "T-1"}}})
        write(d / "dispatch.json", {"schema": "herness.dispatch-projection.r1", "generated_at": "2026-12-19T13:01:00Z", "source": {"source_path": "board.json", "source_revision": "2026-12-19T13:00:00Z", "source_sha256": ""}, "open": 1, "remaining_open": 1})
        # use real builder for dispatch stamp
        from core.dispatch_projection import write_projection
        write_projection(d / "board.json", d / "dispatch.json", generated_at="2026-12-19T13:01:00Z")
        r = reconcile(d)
        self.assertEqual(r["schema"], SCHEMA)
        self.assertTrue(r["ok"], r["issues"])
        self.assertEqual(r["counts"]["board_tasks"], 2); self.assertEqual(r["counts"]["archive_tasks"], 1); self.assertEqual(r["counts"]["legacy_aliases"], 1)

    def test_detects_duplicate_collision_unknown_question_stale_dispatch(self):
        tmp = Path(tempfile.mkdtemp()); d = tmp / "tasks"; d.mkdir()
        write(d / "board.json", board([task("T-1"), task("T-1"), task("T-2")], updated="2026-12-19T13:00:00Z"))
        write(d / "archive" / "a.json", {"tasks": [task("T-2", "accepted")]})
        write(d / "questions.jsonl", [{"id": "q1", "task_id": "T-404"}], jsonl=True)
        write(d / "dispatch.json", {"generated_at": "2026-12-19T11:37:00Z", "remaining_open": 44})
        write(d / "legacy-map.json", {"schema": "x", "items": {"task-5": {"task_id": "T-1"}}})
        r = reconcile(d)
        codes = [i["code"] for i in r["issues"]]
        for c in ("duplicate_id", "id_collision_board_archive", "question_unknown_task", "dispatch_projection_stale"):
            self.assertIn(c, codes)
        self.assertFalse(r["ok"])
        self.assertTrue(any(i.get("where") == "board" and i.get("count") == 2 for i in r["issues"]))

    def test_alias_unknown_canonical_detected(self):
        tmp = Path(tempfile.mkdtemp()); d = tmp / "tasks"; d.mkdir()
        write(d / "board.json", board([task("T-1")], updated="2026-12-19T13:00:00Z"))
        write(d / "legacy-map.json", {"items": {"task-5": {"task_id": "T-999"}}})
        codes = [i["code"] for i in reconcile(d)["issues"]]
        self.assertIn("alias_unknown_canonical", codes)

if __name__ == "__main__":
    unittest.main(verbosity=2)
