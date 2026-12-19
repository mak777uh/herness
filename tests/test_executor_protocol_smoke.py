#!/usr/bin/env python3
import json, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bin.subagent_executor import claim_next, record_result, validate_result_evidence

class T431ExecutorProtocol(unittest.TestCase):
    def test_duplicate_and_evidence_gate(self):
        tmp = Path(tempfile.mkdtemp())
        # NEVER mutate the live board in unit tests: copy a minimal isolated board
        board = tmp / "board.json"
        board.write_text(json.dumps({"schema":"herness.tasks.v1","schema_version":1,"revision":1,"updated_at":"2026-12-19T12:00:00Z","updated_by":"lead","tasks":[{"id":"T-999","title":"ui button test","kind":"build","goal":"ui button","acceptance":"test","status":"open","impact":3,"cost":"S","tie":1,"created_at":"2026-12-19T12:00:00Z","ui_impact":"no","ui_note":"test","agent_impact":"no","agent_note":"не влияет"}]}), encoding="utf-8")
        assign = tmp / "assignments.jsonl"
        exec_cfg = {"name":"executor-test-idle","families":["ui"],"provider":"qwen","model":"deepseek-v4.1-flash-1214"}
        res = claim_next(board, exec_cfg, assignments_path=assign)
        self.assertTrue(res.get("assigned"), res)
        # evidence gate rejects empty evidence
        ok, why = validate_result_evidence({"verdict":"PASS","evidence":[]})
        self.assertFalse(ok); self.assertIn("evidence", why)
        ok2, why2 = validate_result_evidence({"verdict":"PASS","evidence":[{"kind":"test","ref":"x"}]})
        self.assertFalse(ok2); self.assertIn("rc", why2)
        ok3, why3 = validate_result_evidence({"verdict":"PASS","evidence":[{"kind":"test","ref":"x","rc":0}]})
        self.assertTrue(ok3, why3)

if __name__ == "__main__":
    unittest.main()
