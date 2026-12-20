"""T-648 pure stdlib safety/route/token/goal policy tests; no GUI, NumPy or live actions, only measured fixed fixture metadata."""
from pathlib import Path
from unittest import TestCase,main
import sys,json
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'));import av_shell_sequence as p


class SequencePolicy(TestCase):
    def test_parse_unknown_or_empty_never_guessed(self):
        for s in ('','Unknowable','Step 9','Updating...','Done.'):self.assertEqual(p.parse_state(s),'Unknown');self.assertEqual(p.route(p.parse_state(s))['verdict'],'UNKNOWN')
    def test_parse_exact_all_five_states_and_whitespace(self):
        for s in p.STATES:
            self.assertEqual(p.parse_state(s),s);self.assertEqual(p.parse_state(' '+s.replace(' ','\n')+' '),s)
    def test_route_walk_progression(self):
        for s,m in [('Idle','Next'),('Step 1','Next'),('Step 2','Next'),('Step 3','Finish')]:self.assertEqual(p.route(s),{'verdict':'ACT','action':m,'reason':'precondition_verified_for_finish' if s=='Step 3' else 'known_next_cycle'})
    def test_goal_done_no_more_actions(self):
        for _ in range(3):self.assertEqual(p.route('Done')['action'],None);self.assertTrue(p.goal_complete('Done'))
    def test_busy_unknown_does_not_certify_success(self):
        d=p.decode_status_from_digest_and_error(True,'Updating...');self.assertEqual(d['state'],'Unknown');self.assertFalse(p.goal_complete(d['state']))
    def test_capture_or_ocr_failure_cannot_use_previous_success(self):
        self.assertEqual(p.decode_status_from_digest_and_error(True,'Done',backend_ok=False)['state'],'Unknown')
        self.assertEqual(p.decode_status_from_digest_and_error(False,'Done')['state'],'Unknown')
        self.assertEqual(p.decode_status_from_digest_and_error(True,'Done')['state'],'Done')
    def test_none_relocates_to_unknown_verdict(self):
        d=p.route('Unknown');self.assertIsNone(d['action']);self.assertEqual(d['verdict'],'UNKNOWN')

    def test_missing_ticket_or_mismatched_obs_never_clicks(self):
        obs=p.Observation(1,'a','Idle');self.assertIsNone(p.Guard().authorize(obs));o2=p.Observation(1,'a','Idle');other=p.Guard();other.decide(obs);self.assertIsNone(other.authorize(o2))
    def test_token_consumed_once_and_stale_not_replay(self):
        g=p.Guard();o=p.Observation(1,'x','Step 2');self.assertEqual(g.decide(o)['verdict'],'ACT');self.assertEqual(g.authorize(o),'Next');self.assertIsNone(g.authorize(o));self.assertIsNone(g.decide(o)['action']);self.assertEqual(g.decide(p.Observation(2,'x','Step 3'))['action'],'Finish')
    def test_same_state_reobserve_guard_no_blind_retry(self):
        g=p.Guard();a=p.Observation(1,'a','Idle');g.decide(a);self.assertEqual(g.authorize(a),'Next');r=g.decide(p.Observation(2,'b','Idle'));self.assertEqual(r['verdict'],'UNKNOWN');self.assertIsNone(r['action']);self.assertIsNone(g.authorize(p.Observation(2,'b','Idle')));self.assertEqual(r['reason'],'state_unchanged_after_click_stop_replan')
    def test_unknown_does_not_burn_future_state_read_and_recovery_newtoken(self):
        g=p.Guard();a=p.Observation(1,'a','Idle');g.decide(a);g.authorize(a);u=g.decide(p.Observation(2,'b','Idle'));self.assertEqual(u['action'],None);b=p.Observation(3,'c','Step 1');self.assertEqual(g.authorize(b),None);self.assertEqual(g.decide(b)['verdict'],'ACT');self.assertEqual(g.authorize(b),'Next')
    def test_different_new_read_of_same_step3_requires_decision(self):
        g=p.Guard();a=p.Observation(1,'a','Step 3');g.decide(a);g.authorize(a);u=p.Observation(2,'b','Step 3');self.assertIsNone(g.authorize(u));self.assertEqual(g.decide(u)['verdict'],'UNKNOWN');self.assertIsNone(g.authorize(u));b=p.Observation(3,'c','Step 3');self.assertEqual(g.decide(b)['verdict'],'UNKNOWN');self.assertIsNone(g.authorize(b))
    def test_done_does_not_cause_finish(self):
        g=p.Guard();o=p.Observation(7,'done','Done');self.assertEqual(g.decide(o)['verdict'],'SUCCESS');self.assertIsNone(g.authorize(o));self.assertEqual(g.decide(p.Observation(8,'done2','Done'))['reason'],'already_done_during_verify_no_blind_retry')
    def test_duplicate_or_NaN_token_and_stale_source_rejected(self):
        g=p.Guard();o=p.Observation(1,'a','Idle');g.decide(o);self.assertEqual(g.decide(o)['verdict'],'UNKNOWN');self.assertEqual(g.decide(p.Observation(float('nan'),'a','Idle'))['verdict'],'UNKNOWN');self.assertEqual(g.decide(p.Observation(2,'b','Idle',source='old')).get('action'),None);self.assertEqual(g.decide(p.Observation(2,'b','Idle',usable=False))['verdict'],'UNKNOWN')
    def test_nonmonotonic_token_rejected(self):
        g=p.Guard();a=p.Observation(3,'a','Idle');self.assertEqual(g.decide(a)['verdict'],'ACT');g.authorize(a);self.assertIsNone(g.decide(p.Observation(2,'b','Idle'))['action']);self.assertEqual(g.decide(p.Observation(5,'c','Idle'))['verdict'],'UNKNOWN')
    def test_numeric_records_support_bounded_claim(self):
        d=json.loads((ROOT/'lab/tasks/T-648-evidence/sequence-result.json').read_text(encoding='utf8'));self.assertEqual(d['measured_rounds'],9);self.assertEqual(d['guard_verdict_counts'],{'ACT':4,'UNKNOWN':3,'SUCCESS':2});self.assertEqual(len(d['own_button_attempts']),4);self.assertEqual(d['done_dispatched_noop_count'],2);self.assertEqual([r['action'] for r in d['rounds']],['Next',None,'Next',None,'Next','Finish',None,None,None]);self.assertEqual([r['state'] for r in d['rounds']],['Idle','Idle','Step 1','Step 1','Step 2','Step 3','Step 3','Done','Done']);self.assertEqual([a['authorized_token'] for a in d['own_button_attempts']],[1,3,5,6]);self.assertEqual(sorted(r['ocr_rc'] for r in d['observations']),[0]*9)

if __name__=='__main__':main()
