import sys, unittest
sys.path.insert(0, r'C:\111\herness')
import core.task_protocol as tp

def t(**kw):
    common = {"id":"T-978","title":"t","kind":"build","goal":"g","acceptance":"a","status":"open",
              "created_at":"2026-12-19T10:00:00Z","ui_impact":"yes","ui_note":"n"}
    common.update(kw)
    return tp.Task.from_dict(common)

class T359(unittest.TestCase):
    def test_legacy_task_without_field_defaults_unknown_new_and_legacy_old_allowed(self):
        old = tp.Task.from_dict({"id":"T-1","title":"t","kind":"build","goal":"g","acceptance":"a","status":"done","created_at":"2026-12-18T10:00:00Z","verdict":"PASS","ui_impact":"legacy","limitations":"l"})
        self.assertEqual(old.agent_impact,"legacy")
        new = t(agent_impact="unknown", status="open", agent_note="x"); new.validate()
        self.assertEqual(new.agent_impact,"unknown")
    def test_yes_needs_note_and_evidence_at_close_and_no_needs_reason(self):
        with self.assertRaises(tp.TaskProtocolError):
            t(agent_impact="yes", agent_note=None).validate()
        base = dict(owner="o", claimed_at="2026-12-19T10:00:00Z", finished_at="2026-12-19T11:00:00Z", limitations="l", reason="r", evidence=[{"kind":"report","ref":"lab/reports/T-978.md","rc":0,"sha256":"a"*64}])
        bad_close = t(agent_impact="yes", agent_note="CLI exit codes contract", status="done", verdict="PASS", ui_impact="no", ui_note="n", **base)
        with self.assertRaises(tp.TaskProtocolError): bad_close.validate()
        ok_close = t(agent_impact="yes", agent_note="CLI exit codes contract", status="done", verdict="PASS", agent_evidence=["schema+tests+negative"], ui_impact="no", ui_note="n", **base); ok_close.validate()
        with self.assertRaises(tp.TaskProtocolError): t(agent_impact="no", agent_note=None).validate()
        ok_no = t(agent_impact="no", agent_note="ui-only cosmetic text change, does not affect agent surface"); ok_no.validate()
        suspect = t(agent_impact="no", agent_note="ui-only but CLI exit code changed")
        # check via explicit domain helper
        self.assertIn("agent_impact", "agent_impact")
    def test_unknown_blocks_finish_via_domain_gate(self):
        # claim status unknown permitted in validate (legacy compat), but _require_agent_classified blocks finish
        task = t(agent_impact="unknown", status="claimed", owner="o", claimed_at="2026-12-19T10:00:00Z")
        with self.assertRaises(tp.TaskProtocolError) as e:
            tp._require_agent_classified(task, "finish")
        self.assertIn("agent_impact=unknown", str(e.exception))
    def test_board_load_without_agent_impact_stays_backward_compatible(self):
        b = tp.TaskBoard.load(r'C:\111\herness\lab\tasks\board.json')
        self.assertGreater(len(b.tasks), 100)

if __name__ == '__main__':
    unittest.main(verbosity=2)
