"""T-587 offline synthetic event/plan/recovery controls. Reuses T-566 TaskLedger; not OS runtime or proof of recovery."""
import json,sys,tempfile
from pathlib import Path
from unittest import TestCase,main
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'));sys.path.insert(0,str(ROOT))
import av_event_model_r0 as d

def f(fid,value,ref,ts='2026-12-20T10:00:00Z',until='2026-12-20T12:00:00Z',adapter='synthetic-stat'):
    return {'fact_id':fid,'subject':'artifact','predicate':'sha256','value':value,'source':{'adapter':adapter,'method':'fixture','evidence_ref':ref},'observed_at':ts,'valid_until':until,'evidence_class':'direct','sensitivity':'ordinary'}
def e(key,typ,ts='2026-12-20T10:00:01Z',**kw):
    return {'schema':'av.event.r3.synthetic.v0','event_id':key,'type':typ,'at':ts,**kw}
def make():
    return d.Projection([{'id':'root.export','action':'ensure output','dependencies':[],'requires':['artifact.sha256']},{'id':'child.notify','action':'conditional notify','dependencies':['root.export'],'requires':[]},{'id':'other.log','action':'independent','dependencies':[],'requires':['status.log']}])
def state(p):return d.canon({k:v for k,v in p.__dict__.items() if k not in ('ledger','diagnostic','last')})
def full(p):return d.canon(p.__dict__)
def recorded(p):
    stamp=max(p.watermark_time,'2026-12-20T10:00:05Z')
    s=json.loads(d.canon(p.snapshot(stamp)));q=make();q.last_checkpoint_digest=s['checkpoint']['digest']
    return s,q

class CoreBehavior(TestCase):
    def test_01_fact_diverges_and_root_invalidates(self):
        p=make();p.ledger.append(f('old','a','r0',ts='2026-12-20T09:59:00Z'));x=p.ingest(e('e1','fact_observed',fact=f('new','b','r1')))
        self.assertEqual(x['invalidated'],['root.export']);self.assertEqual(x['reopened'],['child.notify']);self.assertEqual(p.nodes['other.log']['state'],'verified')
    def test_02_same_value_recheck_does_not_change_plan(self):
        p=make()
        # T-591 semantics: the FIRST observation invalidates dependents; a
        # same-value recheck must not mutate plan state any further.
        p.ingest(e('e0','fact_observed',fact=f('old','a','r0')))
        self.assertEqual(p.nodes['root.export']['state'],'invalidated')
        before={'nodes':p.nodes,'dependencies':p.dependencies}
        x=p.ingest(e('e1','fact_observed',fact=f('new','a','r1')))
        self.assertEqual(x['invalidated'],[]);self.assertEqual(x['reopened'],[])
        self.assertEqual({'nodes':p.nodes,'dependencies':p.dependencies},before)
    def test_03_invalidation_blocks_stale_attempt(self):
        p=make();p.ledger.append(f('old','a','r0'));p.ingest(e('e1','invalidate_fact',fact_id='old'))
        with self.assertRaises(d.ProjectionError) as ex:p.ingest(e('dispatch','plan_attempt',node_id='root.export',child_node='child.notify'))
        self.assertEqual(ex.exception.code,'STALE_PLAN_DISPATCH_BLOCKED')
    def test_04_conflict_keeps_old_fact_but_reopens_dependent(self):
        p=make();p.ingest(e('e1','fact_observed',fact=f('fa','old','ref-a',adapter='a')));x=p.ingest(e('e2','fact_observed',fact=f('fb','new','ref-b',adapter='b')))
        self.assertTrue(x['conflict_present']);self.assertEqual(p.nodes['root.export']['state'],'invalidated');self.assertEqual(len(p.ledger._facts),2);self.assertEqual(p.ledger.latest('artifact','sha256').evidence_ref,'ref-b')
    def test_05_time_regression_atomic(self):
        p=make();p.ingest(e('e1','fact_observed',fact=f('fa','old','ref-a')));before=state(p)
        with self.assertRaises(d.ProjectionError) as ex:p.ingest(e('time','fact_observed',ts='2026-12-20T09:59:00Z',fact=f('fb','new','ref-b')))
        self.assertEqual(ex.exception.code,'EVENT_TIME_REGRESSED');self.assertEqual(state(p),before)
    def test_06_duplicate_id_not_counted_again(self):
        p=make();x=e('same','fact_observed',fact=f('fa','old','ref-a'));p.ingest(x);rev=p.journal_revision
        before=state(p);self.assertEqual(p.ingest(x)['status'],'duplicate_ignored');self.assertEqual(p.journal_revision,rev);self.assertEqual(state(p),before)
    def test_07_restart_preserves_provenance_and_invalidation(self):
        p=make();p.ledger.append(f('old','a','r0'));p.ingest(e('e1','fact_observed',fact=f('new','b','r1')));s,q=recorded(p);recovery=q.restore(s)
        self.assertEqual(q.ledger.latest('artifact','sha256').evidence_ref,'r1');self.assertEqual(q.nodes,p.nodes);self.assertEqual(recovery['restored_from'],s['checkpoint']['digest']);self.assertEqual(q.journal[-1]['kind'],'recovery_checkpoint')
    def test_08_tamper_refused_no_state_mutation(self):
        p=make();s,q=recorded(p);s['checkpoint']['nodes']['root.export']['state']='planned';before=state(q)
        with self.assertRaises(d.ProjectionError) as ex:q.restore(s)
        self.assertEqual(ex.exception.code,'CHECKPOINT_INTEGRITY_OR_SELECTION_MISMATCH');self.assertEqual(state(q),before)
    def test_09_invalid_event_rolls_back_all(self):
        p=make();p.ingest(e('e1','fact_observed',fact=f('fa','a','r1')));before=state(p)
        with self.assertRaises(d.ProjectionError):p.ingest(e('bad','unknown_type'))
        self.assertEqual(state(p),before)
    def test_10_timeout_unknown_outcome_blocks_recovery_and_attempt(self):
        p=make();s,q=recorded(p);self.assertEqual(p.ingest(e('timeout','uncertain_dispatch',ts='2026-12-20T10:00:07Z'))['status'],'RECOVERY_RECHECK_REQUIRED');self.assertEqual(p.journal[-1]['kind'],'unknown_effect');old=state(p)
        with self.assertRaises(d.ProjectionError) as ex:p.ingest(e('retry','plan_attempt',ts='2026-12-20T10:00:08Z',node_id='other.log',child_node='root.export'))
        self.assertEqual(ex.exception.code,'RECOVERY_RECHECK_REQUIRED');self.assertEqual(state(p),old);s['uncertain_dispatch']=True
        with self.assertRaises(d.ProjectionError) as ex:q.restore(s)
        self.assertEqual(ex.exception.code,'RECOVERY_RECHECK_REQUIRED');self.assertEqual(q.journal[-1]['kind'],'init')
    def test_11_reconciled_fresh_checkpoint_recovery_preserves_provenance(self):
        p=make();p.ledger.append(f('old','a','r0'));s,q=recorded(p);s['uncertain_dispatch']=True;s['reconciled']=True;cp=q.restore(s)
        self.assertEqual(cp['restored_from'],s['checkpoint']['digest']);self.assertEqual(q.ledger.latest('artifact','sha256').evidence_ref,'r0');self.assertNotEqual(cp['digest'],s['checkpoint']['digest'])
    def test_12_unknown_tail_blocks_recovery(self):
        p=make();s,q=recorded(p);s['unaccounted_tail']=True
        with self.assertRaises(d.ProjectionError) as ex:q.restore(s)
        self.assertEqual(ex.exception.code,'RECOVERY_UNKNOWN_TAIL')
    def test_13_old_fact_cannot_be_reissued_after_expiry(self):
        p=make();p.ledger.append(f('old','a','r0',ts='2026-12-20T08:00:00Z',until='2026-12-20T08:05:00Z'))
        with self.assertRaises(d.ProjectionError) as ex:p.ingest(e('old-again','fact_observed',fact=f('old2','a','r0',ts='2026-12-20T08:00:00Z',until='2026-12-20T08:05:00Z')))
        self.assertEqual(ex.exception.code,'FACT_ALREADY_EXPIRED')
    def test_14_fresh_observation_keeps_evidence_source_and_revision(self):
        p=make();p.ledger.append(f('old','a','r0',ts='2026-12-20T08:00:00Z',until='2026-12-20T08:05:00Z'));p.ingest(e('new','fact_observed',fact=f('new','a','r1',ts='2026-12-20T10:01:01Z',until='2026-12-20T10:05:00Z')))
        self.assertEqual(p.ledger.latest('artifact','sha256').evidence_ref,'r1');self.assertEqual(p.ledger.latest('artifact','sha256').evidence_class,'direct');self.assertEqual(p.ledger.revision,2)
    def test_15_jsonl_roundtrip_and_invalid_json_typed(self):
        p=make();p.ingest(e('e1','fact_observed',fact=f('fa','a','r1')))
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'synthetic.jsonl';d.write_jsonl(path,p.journal);rs=d.read_jsonl(path);self.assertEqual(rs,p.journal);self.assertEqual(path.read_text(encoding='utf-8').splitlines(),[d.canon(x) for x in p.journal]);path.write_text('{bad',encoding='utf-8')
            with self.assertRaises(d.ProjectionError) as ex:d.read_jsonl(path)
            self.assertEqual(ex.exception.code,'JOURNAL_CORRUPT')
    def test_16_unsaved_write_does_not_imply_recovered(self):
        p=make();s,q=recorded(p);s['unaccounted_tail']={'kind':'write_maybe_committed'}
        with self.assertRaises(d.ProjectionError):q.restore(s)
        self.assertEqual(q.ledger.revision,0)

if __name__=='__main__':main()
