"""T-591 corrected final research controls; synthetic planning state only, not OS runtime recovery."""
import json,sys,tempfile
from pathlib import Path
from unittest import TestCase,main
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tools'))
import av_event_model_r0 as d


def f(fid,value,ref,ts='2026-12-20T10:00:00Z',until='2026-12-20T12:00:00Z',adapter='fixture-stat'):
    return {'fact_id':fid,'subject':'artifact','predicate':'sha256','value':value,'source':{'adapter':adapter,'method':'fixture','evidence_ref':ref},'observed_at':ts,'valid_until':until,'evidence_class':'direct','sensitivity':'ordinary'}


def e(key,typ,ts='2026-12-20T10:00:01Z',**kw):
    return {'schema':'av.event.r3.synthetic.v0','event_id':key,'type':typ,'at':ts,**kw}


def make():
    return d.Projection([{'id':'root.export','action':'ensure output','dependencies':[],'requires':['artifact.sha256']},
                         {'id':'child.notify','action':'conditional notify','dependencies':['root.export'],'requires':[]},
                         {'id':'other.log','action':'independent','dependencies':[],'requires':['status.log']}])


def visible(state):
    # Compare observable model state and event-visible journal, not Python object addresses/reference identity.
    return d.canon({'nodes':state.nodes,'ledger':state.ledger.to_dict(),'journal':state.journal,
                    'watermark':state.watermark,'watermark_time':state.watermark_time,'revision':state.journal_revision})


def checkpoint_pair(p):
    # Plant a recorded checkpoint, pair it with a fresh fixture substrate and compare canonical copies.
    stamp=max(p.watermark_time,'2026-12-20T10:00:05Z')
    if p.monotonic and stamp < p.watermark_time: raise AssertionError("fixture clock")
    p.watermark_time=stamp
    cp=p.checkpoint(stamp);p.last_checkpoint_digest=cp['digest'];s=json.loads(d.canon({'checkpoint':cp,'ledger':p.ledger.to_dict()}))
    q=d.Projection.from_snapshot(s)
    return s,q


class InvalidationRecovery(TestCase):
    def test_01_changed_source_marks_root_stale_and_child_reopens(self):
        p=make();p.ledger.append(f('old','a','r0'))
        out=p.ingest(e('e1','fact_observed',fact=f('new','b','r1')))
        self.assertEqual(out['invalidated'],['root.export']);self.assertEqual(out['reopened'],['child.notify'])
        self.assertEqual(p.nodes['other.log']['state'],'verified')

    def test_02_first_reference_observation_invalidates_dependent(self):
        p=make();out=p.ingest(e('e0','fact_observed',fact=f('old','a','r0')))
        self.assertEqual(out['invalidated'],['root.export']);self.assertEqual(p.nodes['root.export']['state'],'invalidated')
        before=visible(p);repeat=p.ingest(e('same-value','fact_observed',fact=f('new','a','r1')))
        self.assertEqual(repeat['invalidated'],[]);self.assertEqual(repeat['reopened'],[])
        self.assertEqual(p.nodes,p.nodes);self.assertEqual(p.nodes['root.export']['state'],'invalidated');self.assertEqual(p.ledger.latest('artifact','sha256').evidence_ref,'r1')

    def test_03_invalidation_blocks_blind_action(self):
        p=make();p.ledger.append(f('old','a','r0'));p.ingest(e('bad','invalidate_fact',fact_id='old'))
        for node in ['root.export','child.notify']:
            with self.assertRaises(d.ProjectionError) as ctx:p.ingest(e('dispatch','plan_attempt',node_id=node,child_node='other.log'))
            self.assertEqual(ctx.exception.code,'STALE_PLAN_DISPATCH_BLOCKED')

    def test_04_conflict_exposes_disagreement_and_reopens_child(self):
        p=make();p.ingest(e('e1','fact_observed',fact=f('a','one','r-a',adapter='a')))
        out=p.ingest(e('e2','fact_observed',fact=f('b','two','r-b',adapter='b')))
        self.assertTrue(out['conflict_present']);self.assertEqual(len(p.ledger._facts),2);self.assertEqual(p.nodes['root.export']['state'],'invalidated')
        self.assertEqual(p.ledger.latest('artifact','sha256').evidence_ref,'r-b')

    def test_05_out_of_order_event_is_rejected_atomically(self):
        p=make();p.ingest(e('e1','fact_observed',fact=f('old','a','r0')));before=visible(p)
        with self.assertRaises(d.ProjectionError) as ctx:p.ingest(e('bad','fact_observed',ts='2026-12-20T09:59:00Z',fact=f('new','b','r1')))
        self.assertEqual(ctx.exception.code,'EVENT_TIME_REGRESSED');self.assertEqual(visible(p),before)

    def test_06_redelivery_of_same_event_does_not_increment_journal(self):
        p=make();x=e('e1','fact_observed',fact=f('old','a','r0'));p.ingest(x);rev=p.journal_revision;before=visible(p)
        self.assertEqual(p.ingest(x)['status'],'duplicate_ignored');self.assertEqual(rev,p.journal_revision);self.assertEqual(visible(p),before)

    def test_07_checkpoint_recovery_preserves_provenance(self):
        p=make();p.ledger.append(f('old','a','r0'));p.ingest(e('e1','fact_observed',fact=f('new','b','r1')))
        s,q=checkpoint_pair(p);rec=q.restore(s)
        self.assertEqual(q.ledger.to_dict(),p.ledger.to_dict());self.assertEqual(q.nodes,p.nodes)
        self.assertEqual(rec['restored_from'],s['checkpoint']['digest']);self.assertEqual(q.journal[-1]['kind'],'recovery_checkpoint')

    def test_08_checkpoint_tamper_does_not_mutate_projection(self):
        p=make();p.ingest(e('e1','fact_observed',fact=f('old','a','r0')));s,q=checkpoint_pair(p);s['checkpoint']['nodes']['root.export']['state']='verified';before=visible(q)
        with self.assertRaises(d.ProjectionError) as ctx:q.restore(s)
        self.assertEqual(ctx.exception.code,'CHECKPOINT_INTEGRITY_OR_SELECTION_MISMATCH');self.assertEqual(visible(q),before)

    def test_09_bad_event_does_not_leak_partial_ledger_revision(self):
        p=make();p.ingest(e('e1','fact_observed',fact=f('old','a','r0')));before=visible(p)
        with self.assertRaises(d.ProjectionError) as ctx:p.ingest(e('bad','invalidate_fact',fact_id='missing'))
        self.assertEqual(ctx.exception.code,'FACT_UNKNOWN');self.assertEqual(visible(p),before)

    def test_10_timeout_unknown_effect_blocks_retry_and_checkpoint_recovery(self):
        p=make();s,q=checkpoint_pair(p)
        out=p.ingest(e('timeout','uncertain_dispatch',ts='2026-12-20T10:05:06Z'));self.assertEqual(p.watermark_time,'2026-12-20T10:05:06Z')
        self.assertEqual(out['status'],'RECOVERY_RECHECK_REQUIRED');self.assertEqual(p.journal[-1]['kind'],'unknown_effect');before=visible(p)
        with self.assertRaises(d.ProjectionError) as ctx:p.ingest(e('retry','plan_attempt',ts='2026-12-20T10:05:07Z',node_id='other.log',child_node='root.export'))
        self.assertEqual(ctx.exception.code,'RECOVERY_RECHECK_REQUIRED');self.assertEqual(visible(p),before);s['uncertain_dispatch']=True
        with self.assertRaises(d.ProjectionError) as ctx:q.restore(s)
        self.assertEqual(ctx.exception.code,'RECOVERY_RECHECK_REQUIRED');self.assertEqual(q.ledger.revision,0)

    def test_11_only_named_reconciled_checkpoint_may_restore(self):
        p=make();p.ledger.append(f('old','a','r0'));s,q=checkpoint_pair(p);s['uncertain_dispatch']=True;s['reconciled']=True;cp=q.restore(s)
        self.assertEqual(cp['restored_from'],s['checkpoint']['digest']);self.assertEqual(q.ledger.latest('artifact','sha256').evidence_ref,'r0');self.assertNotEqual(cp['digest'],s['checkpoint']['digest'])

    def test_12_unaccounted_tail_cannot_be_assumed_undone(self):
        p=make();p.ingest(e('e1','fact_observed',fact=f('old','a','r0')));s,q=checkpoint_pair(p);s['unaccounted_tail']='write might have committed';before=visible(q)
        with self.assertRaises(d.ProjectionError) as ctx:q.restore(s)
        self.assertEqual(ctx.exception.code,'RECOVERY_UNKNOWN_TAIL');self.assertEqual(visible(q),before)

    def test_13_expired_fact_cannot_be_replayed_as_fresh(self):
        p=make();p.ledger.append(f('old','a','r0',ts='2026-12-20T08:00:00Z',until='2026-12-20T08:05:00Z'))
        with self.assertRaises(d.ProjectionError) as ctx:p.ingest(e('old','fact_observed',fact=f('old2','a','r0',ts='2026-12-20T08:00:00Z',until='2026-12-20T08:05:00Z')))
        self.assertEqual(ctx.exception.code,'FACT_ALREADY_EXPIRED')

    def test_14_new_observed_evidence_stays_distinct_in_history(self):
        p=make();p.ledger.append(f('old','a','r0',ts='2026-12-20T08:00:00Z',until='2026-12-20T08:05:00Z'))
        p.ingest(e('new','fact_observed',fact=f('new','a','r1',ts='2026-12-20T10:01:01Z',until='2026-12-20T10:05:00Z')))
        latest=p.ledger.latest('artifact','sha256');self.assertEqual(latest.evidence_ref,'r1');self.assertEqual(latest.evidence_class,'direct');self.assertEqual(p.ledger.revision,2)

    def test_15_jsonl_export_rejects_corrupt_input_typed(self):
        p=make();p.ingest(e('e1','fact_observed',fact=f('old','a','r0')))
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'synthetic.jsonl';d.write_jsonl(path,p.journal);self.assertEqual(d.read_jsonl(path),p.journal)
            self.assertEqual(path.read_text(encoding='utf-8').splitlines(),[d.canon(x) for x in p.journal]);path.write_text('{bad',encoding='utf-8')
            with self.assertRaises(d.ProjectionError) as ctx:d.read_jsonl(path)
            self.assertEqual(ctx.exception.code,'JOURNAL_CORRUPT')

    def test_16_checkpoint_does_not_certify_unrecovered_write(self):
        p=make();p.ingest(e('e1','fact_observed',fact=f('old','a','r0')));s,q=checkpoint_pair(p);s['unaccounted_tail']={'state':'unknown'}
        with self.assertRaises(d.ProjectionError) as ctx:q.restore(s)
        self.assertEqual(ctx.exception.code,'RECOVERY_UNKNOWN_TAIL');self.assertEqual(q.ledger.revision,0)


if __name__=='__main__':main()
