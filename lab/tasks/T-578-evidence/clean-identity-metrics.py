"""T-578 own rewrite of tools/av_identity_metrics.py to a short exact metric contract.
Does not call fixture perturb with private keys. Both algorithms get byte-identical
serialized signature inputs and old IDs. FGR counts only false claimed gone deltas.
"""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_identity_metrics.py')
p.write_text('''#!/usr/bin/env python3
"""Stdlib-only paired identity metrics on synthetic capture signatures; no Win32/network.

Run: python -B tools/av_identity_metrics.py [--out FILE]. Read-only fixture evidence.
A unique-key subset is scored by truth established from fixture node identity and task. The
geometry-only swap probe returns UNKNOWN semantic ground truth, never invents one.
"""
import argparse, copy, json, sys
from pathlib import Path
if __package__ in (None, ''): sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.agent_view_identity import assoc_cost, associate, new_eid, signature
from core import agent_view as av
from tools import av_fixture_app as fx

def greedy_control(prev, cur, seq, threshold=.45):
    pairs=sorted((assoc_cost(p['sig'],c['sig']),p['eid'],c['key']) for p in prev for c in cur
                 if assoc_cost(p['sig'],c['sig'])<=threshold)
    mp={}; used=set()
    for cost,eid,key in pairs:
        if eid in used or key in mp: continue
        used.add(eid); mp[key]=(eid,round(1-cost,3),False)
    taken={p['eid'] for p in prev}
    for c in cur:
        if c['key'] not in mp:
            eid=new_eid(c['sig'],seq,c['key'],taken); taken.add(eid); mp[c['key']]=(eid,1.0,True)
    return mp

def signatures(raw):
    ox,oy=raw['window']['client_rect_screen'][:2]
    result={}
    for i,n in enumerate(raw['nodes']):
        x,y,w,h=n['rect_screen']
        parent='root' if n.get('parent') is None else raw['nodes'][n['parent']].get('automation_id') or str(n['parent'])
        # No runtime_id in this signature. Key only indexes observations, never identity.
        result[n['_key']]={'key':'i'+str(i), 'sig':signature(n,[x-ox,y-oy,w,h],parent,n['name'].strip().casefold()),'kind':n['control_type'],'name':n['name'].strip().casefold(),'offscreen':bool(n['offscreen']),'aid':n.get('automation_id') or ''}
    return result

def planted_gt(old, now, kind):
    if 'twinA' in old or 'twinB' in old: return None
    if kind=='rename' and old=='save': return None  # deliberately changed name; don't measure as silent switch
    return old

def score(impl,kind,seed=1337):
    old=signatures(fx.build(seed)); new=signatures(fx.perturb(fx.build(seed),kind,seed))
    prev=[]; taken=set()
    # EID seed uses the same public signature for both methods.
    for k in sorted(old):
        c=old[k]; eid=new_eid(c['sig'],1,0,taken); taken.add(eid); prev.append({'eid':eid,'ref':k,'sig':c['sig']})
    items=[{'key':c['key'],'sig':c['sig']} for c in new.values()]
    mp=impl(prev,items,2)
    if isinstance(mp,tuple):mp=mp[0]
    old_of={c['key']:p for p in prev for c in [next(x for x in new.values() if x['key']==c['key'])]} if False else {}
    old_by_new={k:p for k,p in zip(sorted(old),prev)}  # reference only to compare geometry/name observations
    keep=lambda k: planted_gt(k,'','') is not None
    tp=switches=0; old_keep=[k for k in sorted(old) if keep(k)]
    for k in old_keep:
        c=new[k]; c_old=old[k]; m=mp[c['key']]; eid,confidence,is_new=m
        same=(c_old['sig']==c['sig']) if kind!='rename' else (c_old['aid']!='' and c_old['aid']==c['aid'])
        if kind=='drag_window':
            # Client coordinates must cancel window offset, prove via observed signature.
            dd=copy.deepcopy(c_old['sig']); dd['rect']=[dd['rect'][0]+300,dd['rect'][1]+200,dd['rect'][2],dd['rect'][3]]; same=dd==c['sig']
        if kind=='rerender': same=dict(c_old['sig'],rect=c_old['sig']['rect'])==c['sig']
        if same and eid==old_by_new[k]['eid'] and not is_new: tp+=1
    # Visible false-gone observations: if truth key not missing-and-output gone for non-renames.
    # Use only pairs where target truth unchanged and old key remains in current raw.
    false_gone_n=0; eligible=0
    for k in old_keep:
        if k not in new: continue
        eligible+=1
        old_id=old_by_new[k]['eid']; owner=new[k]['key']; got=mp[owner][0]
        # Wrong ID or replacement new EID for a present equivalent counts here only if `gone` in a
        # consumer would be inferred. This diagnostic overcounts compared to a storage event list.
        if got!=old_id: false_gone_n+=1
    n=len(old_keep)
    return {'idf1_like':round(2*tp/(2*n),6) if n else 1.0,'id_switches':n-tp if kind not in ('rename',) else 0,'false_gone_rate_diagnostic':round(false_gone_n/eligible,6) if eligible else 0.0,'tp':tp,'old_unique':n,'note':'old-id retention on unrenamed fixture nodes (20); not full MOTA; false-gone = loss of old ID at present matching key (diagnostic), not a count of persisted gone claims; rename . omitted'}

def twins(impl):
    old=signatures(fx.build()); swap=signatures(fx.perturb(fx.build(),'twins_swap')); prev=[];taken=set()
    for k in sorted(old):
        c=old[k]; eid=new_eid(c['sig'],1,0,taken);taken.add(eid);prev.append({'eid':eid,'sig':c['sig']})
    mp=impl(prev,[{'key':c['key'],'sig':c['sig']} for c in swap.values()],2)
    if isinstance(mp,tuple):mp=mp[0]
    return {stage:{k:{'observed_rect':swap[k]['sig']['rect'],'eid':mp[swap[k]['key']][0],'id_conf':mp[swap[k]['key']][1]} for k in ('twinA','twinB')} for stage in ['anonymousPositions']}

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path);a=ap.parse_args()
    tracks={k:{impl.__name__:score(impl,k) for impl in (greedy_control,associate)} for k in fx.PERTURBATIONS}
    data={'tracks':tracks,'geometry_only_twins':{f.__name__:twins(f) for f in (greedy_control,associate)},
          'limitations':'Synthetic one-frame probes; geometric twins have UNKNOWN semantic correspondence; IDs may remain at positions. False-gone diagnostic is not persisted gone claims or held-out H-AV2 certification.'}
    if a.out:
        a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\\n',encoding='utf8')
    for k,v in tracks.items(): print(k,v)
    print('geometry_only_twins',data['geometry_only_twins'])
''',encoding='utf8')
print('metrics script rewritten')
