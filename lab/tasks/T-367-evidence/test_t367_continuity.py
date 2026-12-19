import sys, unittest
sys.path.insert(0, r'C:\111\herness')
from core.continuity import compute_continuation_state

def ev(kind="report", ref="lab/reports/T-1.md"):
    return {"kind": kind, "ref": ref, "rc": 0, "sha256": "a"*64}

class T367(unittest.TestCase):
    def test_reported_done_but_unverified_is_blocked(self):
        task = {"id": "T-1", "status": "done", "verdict": "PASS", "limitations": "l", "evidence": [ev()]}
        s = compute_continuation_state(task, {})
        self.assertTrue(s["reported"]["done_claim"])
        self.assertFalse(s["verified"]["verified_ok"])
        self.assertFalse(s["continuation_ready"])
        codes = [b["code"] for b in s["blockers"]]
        self.assertIn("unverified_completion", codes)
        self.assertIn("verify_before_accept", s["next_safe_action"])

    def test_verified_done_with_evidence_is_ready(self):
        task = {"id": "T-1", "status": "accepted", "verdict": "PASS", "limitations": "l", "evidence": [ev()],
                "verification": {"ok": True}, "acceptance_record": {"id": "acc1"}}
        s = compute_continuation_state(task, {})
        self.assertTrue(s["continuation_ready"])
        self.assertTrue(s["verified"]["verified_ok"])
        self.assertIn("nothing_to_continue", s["next_safe_action"])

    def test_stale_revision_unread_comments_lease_and_side_effects(self):
        task = {"id": "T-2", "status": "claimed", "verdict": None, "limitations": "", "evidence": []}
        pack = {"lease_generation": 1, "open_work": ["do step B"], "termination_reason": "context_limit"}
        s = compute_continuation_state(task, pack, board_revision=5, task_revision=4,
                                       lease={"holder": "other-exec", "generation": 2},
                                       comments=[{"id": "c1", "read_by": {"new-executor": False}}],
                                       unresolved_side_effects=[{"op_id": "op-1"}])
        codes = {b["code"] for b in s["blockers"]}
        for c in ("stale_revision", "unread_comments", "stale_lease", "lease_held", "unresolved_side_effects"):
            self.assertIn(c, codes)
        self.assertIn("refresh_pack_before_any_action", s["next_safe_action"])
        self.assertEqual(s["open_work"], ["do step B"])

    def test_open_work_continuation_when_clean(self):
        task = {"id": "T-3", "status": "running", "verdict": None, "limitations": "", "evidence": []}
        pack = {"open_work": ["finish tests"], "termination_reason": "context_limit"}
        s = compute_continuation_state(task, pack)
        self.assertTrue(s["continuation_ready"])
        self.assertIn("continue_open_work", s["next_safe_action"])
        # unread comment for another reader does not block this reader
        s2 = compute_continuation_state(task, pack, comments=[{"id": "c1", "read_by": {"other": False}}])
        self.assertTrue(s2["continuation_ready"])

    def test_missing_evidence_and_limitations_block_done(self):
        task = {"id": "T-4", "status": "done", "verdict": "PASS", "limitations": "", "evidence": []}
        s = compute_continuation_state(task, {})
        codes = {b["code"] for b in s["blockers"]}
        self.assertIn("missing_evidence", codes)
        self.assertIn("missing_limitations", codes)

if __name__ == '__main__':
    unittest.main(verbosity=2)
