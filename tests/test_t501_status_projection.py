import unittest, json, tempfile
from pathlib import Path
from core.status_projection import project_agents, project_tasks, project

class T501(unittest.TestCase):
    def rows(self): return [
        {"event":"claimed","executor":"executor-ui","task_id":"T1","assignment_id":"A1","claimed_at":"t1","assigned_at":"t1"},
        {"event":"closed","executor":"executor-ui","task_id":"T1","closed_at":"t2"},
        {"event":"claimed","executor":"executor-code","task_id":"T2","assignment_id":"A2","claimed_at":"t3"},
    ]
    def test_agent_busy_idle_and_closed_count(self):
        a={x.executor:x for x in project_agents(self.rows())}
        self.assertEqual(a["executor-ui"].status,"idle"); self.assertEqual(a["executor-ui"].closed_count,1)
        self.assertEqual(a["executor-code"].status,"busy"); self.assertEqual(a["executor-code"].task_id,"T2")
        self.assertEqual(a["executor-research"].status,"idle")
    def test_unclosed_then_reclaim_same_task(self):
        rows=self.rows()+[{"event":"claimed","executor":"executor-code","task_id":"T9","assignment_id":"A9","claimed_at":"t4"}]
        a={x.executor:x for x in project_agents(rows)}; self.assertEqual(a["executor-code"].task_id,"T9"); self.assertEqual(a["executor-code"].assignment_id,"A9")
    def test_task_projection_and_summary(self):
        t=project_tasks({"tasks":[{"id":"T1","status":"done","owner":"x","verdict":"PASS","title":"a"},{"id":"T2","status":"open"}]})
        self.assertEqual(t[0].verdict,"PASS"); self.assertEqual(t[1].status,"open")
    def test_project_reads_files(self):
        with tempfile.TemporaryDirectory() as d:
            bp=Path(d)/"b.json"; ap=Path(d)/"a.jsonl"; bp.write_text(json.dumps({"tasks":[{"id":"T1","status":"claimed","owner":"executor-ui"}]}),encoding="utf-8"); ap.write_text("\n".join(json.dumps(r) for r in self.rows()),encoding="utf-8")
            p=project(bp,ap); self.assertEqual(p["schema"],"herness.status-projection.v1"); self.assertEqual(p["summary"]["claimed"],1); self.assertEqual(len(p["agents"]),3)
    def test_bad_jsonl_lines_ignored(self):
        with tempfile.TemporaryDirectory() as d:
            ap=Path(d)/"a.jsonl"; ap.write_text("not json\n"+json.dumps({"event":"claimed","executor":"executor-ui","task_id":"T1"}),encoding="utf-8"); a={x.executor:x for x in project_agents(ap)}; self.assertEqual(a["executor-ui"].status,"busy")
if __name__=="__main__": unittest.main()
