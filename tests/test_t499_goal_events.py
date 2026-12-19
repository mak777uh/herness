import unittest
from core.goal_events import GoalStore, GoalState, GoalRef, GoalActivation, GoalError
class T499(unittest.TestCase):
    def setUp(self):
        self.s=GoalStore(GoalState(GoalRef("g1",1),max_rounds=2)); self.r=GoalRef("g1",1); self.a=GoalActivation()
    def test_ref_validation(self):
        for bad in (("",1),("g",0),("g",-1),("g",True)):
            with self.assertRaises(GoalError): GoalRef(*bad)
    def test_cas_revision_increment_and_stale_refused(self):
        s=self.s.mutate(self.r, note="n"); self.assertEqual(s.ref.revision,2); self.assertEqual(s.note,"n")
        with self.assertRaises(GoalError) as ctx: self.s.mutate(self.r, note="x")
        self.assertEqual(ctx.exception.code,"stale-ref"); self.assertEqual(self.s.state().note,"n")
    def test_unknown_field_phase_and_terminal_immutable(self):
        with self.assertRaises(GoalError): self.s.mutate(self.r, bogus=1)
        with self.assertRaises(GoalError): self.s.mutate(self.r, phase="weird")
        self.s.mutate(self.r, phase="completed"); cur=self.s.state().ref
        with self.assertRaises(GoalError) as ctx: self.s.mutate(cur, note="x")
        self.assertEqual(ctx.exception.code,"terminal")
    def test_activation_separate_from_durable_phase(self):
        with self.assertRaises(GoalError) as ctx: self.s.start_round(self.r, self.a)
        self.assertEqual(ctx.exception.code,"not-activated")
        self.a.arm(); s=self.s.start_round(self.r, self.a); self.assertEqual(s.rounds,1); self.assertEqual(s.ref.revision,2)
        self.a.disarm()
        with self.assertRaises(GoalError): self.s.start_round(self.s.state().ref, self.a)
    def test_round_limit_and_non_active_blocked(self):
        self.a.arm(); self.s.start_round(self.r,self.a); self.s.start_round(self.s.state().ref,self.a)
        with self.assertRaises(GoalError) as ctx: self.s.start_round(self.s.state().ref,self.a)
        self.assertEqual(ctx.exception.code,"round-limit")
        s2=GoalStore(GoalState(GoalRef("g2",1),phase="blocked")); self.a.arm()
        with self.assertRaises(GoalError) as ctx: s2.start_round(GoalRef("g2",1),self.a)
        self.assertEqual(ctx.exception.code,"not-active")
    def test_events_shape(self):
        self.assertEqual(self.s.events()[0]["revision"],1); self.assertEqual(self.s.events()[0]["type"],"goal.state")
if __name__=="__main__": unittest.main()
