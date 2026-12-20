"""Read exact baseline from git, compare direct associate() on fixture observations."""
from pathlib import Path
import json, subprocess, sys
sys.path.insert(0, r'C:\111\herness')
from core import agent_view as av, agent_view_identity as ident
from tools import av_fixture_app as fx
source=subprocess.check_output(['git','-C',r'C:\111\herness','show','HEAD:core/agent_view_identity.py']).decode()
base={}; exec(compile(source,'before_identity.py','exec'),base)

def observation(raw):
    ox,oy=raw['window']['client_rect_screen'][:2]
    idx={}
    for i,n in enumerate(raw['nodes']):
        row=dict(n)
        if 'automation_id' not in row: row['automation_id']=row.pop('aid',None)
        if 'rect' in row: row['rect_screen']=row.pop('rect')
        if 'rect_screen' not in row: row['rect_screen']=[row['_rect'][0]+ox,row['_rect'][1]+oy,row['_rect'][2],row['_rect'][3]]
    # use serialized snapshot sigs for exact comparison, avoid synthetic provider transformation
    sink=sys.stdout; sys.stdout=__import__('io').StringIO()
    try: d=av.make_snapshot(raw,seq=1,at_ms=1000)
    finally: sys.stdout=sink
    return [{'key':i,'sig':e['sig']} for i,e in enumerate(d['entities'])]

before=av.make_snapshot(fx.build(),seq=1,at_ms=1000)
out={}
for kind in fx.PERTURBATIONS:
    b=before['entities']
    cur=observation(fx.perturb(fx.build(),kind))
    key=(lambda s:str([s['rect'][0]-300,s['rect'][1]-200,s['rect'][2],s['rect'][3]])) if kind=='drag_window' else (lambda s:s['aid'] or str(s['rect']))
    pold=[{'eid':e['eid'],'sig':e['sig']} for e in b]
    results=[]
    for impl in (base['associate'],ident.associate):
        mp,h=impl(pold,cur,2)
        results.append({'mapping':{str(k):list(v) for k,v in mp.items()},'hypotheses':h})
    def score(mp):
        eligible=mp
        pairs=[]
        for p in b:
            if p['sig']['nm']=='ok': continue
            pairs.append((p['eid'], [v[0] for k,v in eligible.items() if False]))
        # Only count retained old IDs at same semantic key, denominator old non-twin + current non-twin;
        # for twins, report geometry independent set separately.
        old={p['eid']:key(p['sig']) for p in b if p['sig']['nm']!='ok'}
        new={key(c['sig']):c['key'] for c in cur if c['sig']['nm']!='ok'}
        mp={int(k):v for k,v in mp.items()}
        actual=sum(1 for k in new if old.get(mp[new[k]][0])==k)
        # Added controls lack a previous GT, so new-key rate is reported only for add.
        total=len(old)
        return {'old_kept_same_key':actual,'old_total':total,'idf1_definition':'2*old_kept/(old_total+non_twin_current)', 'score':round(2*actual/(total+len(new)),6)}
    out[kind]={'before':{'metrics':score(results[0]['mapping']),'hypotheses':len(results[0]['hypotheses']),'swap':[mp for mp in results[0]['mapping'].values() if mp[0] in [e['eid'] for e in b if e['sig']['nm']=='ok']], 'mapping':results[0]['mapping']}, 'after':{'metrics':score(results[1]['mapping']),'hypotheses':len(results[1]['hypotheses']),'swap':[mp for mp in results[1]['mapping'].values() if mp[0] in [e['eid'] for e in b if e['sig']['nm']=='ok']], 'mapping':results[1]['mapping']}}
if __name__=='__main__':
    dest=Path(__file__).parent/'direct-before-after.json'
    dest.write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
    for k,v in out.items(): print(k, v['before']['metrics'], v['before']['hypotheses'],v['after']['metrics'],v['after']['hypotheses'])
