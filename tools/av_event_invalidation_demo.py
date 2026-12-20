"""T-591 compact deterministic synthetic demonstration wrapper. Not runtime capture/authorization; no file mutation or OS actions."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import av_event_model_r0 as r0


def run_demo() -> dict:
    p=r0.Projection([{'id':'export','action':'ensure synthetic output','dependencies':[],'requires':['artifact.sha256']},
                     {'id':'notify','action':'notify conditionally','dependencies':['export'],'requires':[]}])
    def ev(n,t,ts='2026-12-20T10:00:01Z',**kw):return {'schema':'av.event.r3.synthetic.v0','event_id':n,'type':t,'at':ts,**kw}
    def fact(i,val,ref,ts='2026-12-20T10:00:00Z'):
        return {'fact_id':i,'subject':'artifact','predicate':'sha256','value':val,'source':{'adapter':'fixture','method':'synthetic','evidence_ref':ref},'observed_at':ts,'valid_until':'2026-12-20T11:00:00Z','evidence_class':'direct'}
    p.ledger.append(fact('f0','before','r0'))
    changed=p.ingest(ev('e1','fact_observed',ts='2026-12-20T10:00:01Z',fact=fact('f1','after','r1')))
    snap=p.snapshot('2026-12-20T10:00:02Z'); q=r0.Projection.from_snapshot(snap)
    recovered=q.restore(snap)
    return {'status':'SYNTHETIC_ONLY','changed':changed,'states':{k:n['state'] for k,n in p.nodes.items()},
            'source_evidence_ref':q.ledger.latest('artifact','sha256').evidence_ref,
            'recovery_checkpoint':recovered['digest'],'old_checkpoint':snap['checkpoint']['digest']}


if __name__=='__main__':
    import json
    print(json.dumps(run_demo(),ensure_ascii=False,sort_keys=True))
