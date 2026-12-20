"""Control comparison on serialized v2 non-twin signatures; exact source from 4f256ec5 parent."""
from pathlib import Path
import copy, json, sys, subprocess
sys.path.insert(0, r'C:\111\herness')
from core import agent_view as av, agent_view_identity as cur
from tools import av_fixture_app as fx
src=subprocess.check_output(['git','-C',r'C:\111\herness','show','4f256ec5^:core/agent_view_identity.py']).decode()
old={}; exec(compile(src,'baseline','exec'),old)
r={}
for kind in fx.PERTURBATIONS:
    before=av.make_snapshot(fx.build(),seq=1,at_ms=1000)
    raw=fx.perturb(fx.build(),kind)
    # Force no debug output.
    import io,contextlib
    with contextlib.redirect_stdout(io.StringIO()): after=av.make_snapshot(raw,seq=1,at_ms=1000)
    raw['nodes'][-2]['_key']='twinA';raw['nodes'][-1]['_key']='twinB'
    def sig(n):
        return cur.signature(n,[n['rect_screen'][0]-108,n['rect_screen'][1]-131,n['rect_screen'][2],n['rect_screen'][3]],'root',n['name'].strip().casefold())
    # Use fixture public sigs for observations; the canonical output is compared by automation role/geometry.
    c=[{'key':i,'sig':sig(n)} for i,n in enumerate(raw['nodes'])]
    greedy_m,hy=old['associate'](before['entities'],c,2); arr,_=cur.associate(before['entities'],c,2)
    def losses(mapping):
        lose=[]; oldids={e['eid']:e for e in before['entities']}
        for n, curitem in zip(raw['nodes'],c):
            k=n['_key']; g=mapping[curitem['key']]
            if k in ('twinA','twinB'):
                continue
            # current matching comparable object is non-twins address by name unless move.
            if k=='save' and kind=='rename': continue
            if kind=='move' and k=='name': continue
            # observe expected GT by unchanged key; semantic object tracked via fixture key but no consumer GT.
            import sys
            sys.path.insert(0, r'C:\111\herness')
            from tools.av_identity_metrics import signatures
            ob=signatures(fx.build())[k]['sig']; expected=next(e['eid'] for e in before['entities'] if e['sig']==ob)
            if g[0]!=expected or g[2]: lose.append(k)
        return lose
    r[kind]={'greedy':{'idf1_like':(19-len(losses(greedy_m)))/20 if kind not in ['remove','rename','add'] else (18-len(losses(greedy_m)))/19,'lost_at_comparable':losses(greedy_m)},'hungarian':{'idf1_like':(19-len(losses(arr)))/20 if kind not in ['remove','rename','add'] else (18-len(losses(arr)))/19,'lost_at_comparable':losses(arr)}}
print(json.dumps(r,indent=2))
Path(__file__).with_name('v2-comparison.json').write_text(json.dumps(r,indent=2))
