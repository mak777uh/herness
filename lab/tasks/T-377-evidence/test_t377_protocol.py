import sys, unittest
sys.path.insert(0, r'C:\111\herness')
import core.task_protocol as tp

def task(ui_evidence, verdict='PASS', ui_impact='yes', status='done'):
    common = {"id":"T-977","title":"t","kind":"build","goal":"g","acceptance":"a","status":status,
              "owner":"o","claimed_at":"2026-12-19T00:00:00Z","finished_at":"2026-12-19T01:00:00Z",
              "created_at":"2026-12-19T00:00:00Z","ui_impact":ui_impact,"ui_note":"n",
              "limitations":"lim","reason":"r","verdict":verdict,"ui_evidence":ui_evidence,
              "evidence":[{"kind":"report","ref":"lab/reports/T-977.md","rc":0,"sha256":"a"*64}]}
    return tp.Task.from_dict(common)

class T377Proto(unittest.TestCase):
    def test_historical_pass_still_validates_on_load(self):
        # legacy/historical PASS without levels must stay loadable (backward compatibility)
        task("headless egui gate rc0 lab/reports/T-977.md").validate()
        task("Deployed UI live screenshot lab/reports/T-977.md").validate()
    def test_require_t377_pass_blocks_new_pass_without_levels_or_live_cua(self):
        with self.assertRaises(tp.TaskProtocolError) as e:
            tp.require_t377_pass("headless egui gate rc0 lab/reports/T-977.md")
        self.assertIn("T-377", str(e.exception))
        ok = "Visual: screenshots passed; Interaction: live CUA clicks covered; Usability: owner scenario passed; live CUA performed; lab/reports/T-977.md"
        tp.require_t377_pass(ok)
    def test_partial_and_fail_pass_payload_unrestricted(self):
        # PARTIAL is judged by generic validate only; require_t377_pass called only for PASS in finish/submit
        task("Headless egui gate; Visual: not run; Interaction: not run; Usability: not run; live CUA unavailable limitation; lab/reports/T-977.md", verdict="PARTIAL").validate()
        task("x", verdict="FAIL").validate()
        task("x", verdict="VOID").validate()
        task("x", verdict="PASS", ui_impact="no").validate()
    def test_finish_enforces_new_pass_gate(self):
        common = {"id":"T-977","title":"t","kind":"build","goal":"g","acceptance":"a","status":"claimed",
                  "owner":"o","claimed_at":"2026-12-19T00:00:00Z","created_at":"2026-12-19T00:00:00Z",
                  "ui_impact":"yes","ui_note":"n"}
        from core.task_protocol import TaskBoard, SCHEMA
        b=TaskBoard(schema=SCHEMA, updated_at="2026-12-19T00:00:00Z", tasks=(tp.Task.from_dict(common),))
        res={"verdict":"PASS","reason":"r","limitations":"l","ui_evidence":"headless egui lab/reports/T-977.md",
             "evidence":[{"kind":"report","ref":"lab/reports/T-977.md","rc":0,"sha256":"a"*64}]}
        with self.assertRaises(tp.TaskProtocolError):
            b.finish("T-977","o",res)
        # task restored after failed finish
        self.assertEqual(b.task("T-977").status,"claimed")

if __name__ == '__main__':
    unittest.main(verbosity=2)
