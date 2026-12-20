"""T-587 final independent controls using a stable observable fixture and copied canonical records."""
import sys
from pathlib import Path
from unittest import main

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests.test_av_event_r0_controls import CoreBehavior,make,f,e,d,recorded,state


class StableBehavior(CoreBehavior):
    def test_02_same_value_recheck_does_not_change_plan(self):
        p=make()
        p.ingest(e('e0','fact_observed',fact=f('old','a','r0')))
        # Plan state only: journal/watermark legitimately advance on any applied event.
        before={'nodes':p.nodes,'dependencies':p.dependencies}
        r=p.ingest(e('e1','fact_observed',fact=f('new','a','r1')))
        self.assertEqual(r['invalidated'],[]);self.assertEqual(r['reopened'],[])
        self.assertEqual({'nodes':p.nodes,'dependencies':p.dependencies},before)

    def test_07_restart_preserves_provenance_and_invalidation(self):
        p=make();p.ledger.append(f('old','a','r0'))
        p.ingest(e('e1','fact_observed',fact=f('new','b','r1')))
        s,q=recorded(p);rec=q.restore(s)
        self.assertEqual(q.ledger.latest('artifact','sha256').evidence_ref,'r1')
        self.assertEqual(q.nodes,p.nodes)
        self.assertEqual(rec['restored_from'],s['checkpoint']['digest'])
        self.assertEqual(q.journal[-1]['kind'],'recovery_checkpoint')


if __name__=='__main__':main()
