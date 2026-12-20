"""Frame-pair IDF1 and switch counts by stable fixture shape (not index after insertion)."""
from pathlib import Path
import json, sys
sys.path.insert(0, r'C:\111\herness')
from core import agent_view as av
from core import agent_view_identity as ident
from tools import av_fixture_app as fx

def pairs_for(a,b):
    # Evaluate only exact key semantics on unambiguous sets; positions shuffled on twin swap
    # deliberately make geometry non-injective. Compare IDs by unique control identity.
    shape=lambda e: (e['sig']['aid'] or 'no_aid', e['kind'], e['sig']['ct'], e['sig']['nm'])
    before={shape(e):e for e in a['entities']}
    after={shape(e):e for e in b['entities']}
    amb = any(v>1 for v in __import__('collections').Counter(shape(e) for e in a['entities']).values())
    empty=set(before)-set(after); new=set(after)-set(before)
    # For add/remove only common identities are unambiguous on this metric. Any rename /
    # move changes shape, so compare via non-perturbed automation IDs / exact rect fallback.
    return before,after,amb,len(empty),len(new)

def metrics(a,b,kind):
    if kind in ('twins_swap','virtualize','password_canary','disable','rerender'):
        key=lambda e: e['sig']['aid'] or str(e['sig']['rect'])
    elif kind=='drag_window':
        key=lambda e: e['sig']['aid'] or str([e['sig']['rect'][0]-300,e['sig']['rect'][1]-200,e['sig']['rect'][2],e['sig']['rect'][3]])
    elif kind=='rename':
        key=lambda e: e['sig']['aid'] or e['sig']['nm']
    else:
        key=lambda e: e['sig']['aid'] or ('nm',e['sig']['nm'])
    pa={key(e):e['eid'] for e in a['entities'] if key(e)!=('nm','ok')}
    pb={key(e):e['eid'] for e in b['entities'] if key(e)!=('nm','ok')}
    if kind=='twins_swap':
        # IDs cannot be tested by geometry: it changes on the swap. The unordered EID set is recorded separately.
        return {'ambiguous_twins':True,'twin_eids_before':sorted(e['eid'] for e in a['entities'] if e['sig']['nm']=='ok'),
                'twin_eids_after':sorted(e['eid'] for e in b['entities'] if e['sig']['nm']=='ok'),
                'twin_hypotheses': [d['type'] for d in b['deltas'] if d['type'] in ('identity_split','identity_merge')]}
    common=set(pa)&set(pb)
    # one-frame identifiers by geometry/role; renamed may be new EID; only exact IDs scored here.
    tp=sum(pa[k]==pb[k] for k in common)
    total=len(pa)
    idf1=2*tp/(total+len(pb)) if total+len(pb) else 1.0
    changed=sum(pa[k]!=pb[k] for k in common)
    return {'IDF1':round(idf1,6),'frames':1,'matched':total,'gt':len(pb),'missed_new':len(set(pb)-common),'switches':changed}
if __name__=='__main__':
    report={}
    for p in fx.PERTURBATIONS:
        raw=fx.build(); prev=av.make_snapshot(raw,seq=1,at_ms=1000)
        doc=av.make_snapshot(fx.perturb(raw,p),prev=prev,seq=2,at_ms=1500)
        report[p]=metrics(prev,doc,p)
    print(json.dumps(report,indent=2,ensure_ascii=False))
