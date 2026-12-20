"""T-613 compact finish edits on our own mock. Make receipt digest include public state; reject
unknown fixture controls; forbid duplicate events / invalid numeric types, initial scan off-by-one."""
from pathlib import Path
r=Path(r'C:\111\herness')
p=r/'tools/av_screen_shell_mock.py';s=p.read_text(encoding='utf8')
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a));s=s.replace(a,b)
rep("'state_sha256':_hash({'events_seq':seq,'ts':ts,'cells':new})", "'state_sha256':_hash({'events_seq':seq,'ts':ts,'cells':new,'mutation_counts':{'clicks':state['clicks']+int(kind=='click'),'types':state['types']+int(kind=='type')}})")
rep("    if kind not in ('click','type') or not isinstance(target,str) or target not in state['cells']:raise InvalidInput('unknown action or eid')\n", "    if kind not in ('click','type') or not isinstance(target,str) or target not in state['cells']:raise InvalidInput('unknown action or eid')\n    if any(k not in ('click','type') for k in [kind]) or any(not k in ('type','eid','text') for k in action):raise InvalidInput('unexpected action field')\n")
rep("    if kind=='type':\n        txt=action.get('text')", "    if kind=='type':\n        txt=action.get('text')")
rep("    changed=[k for k in new if k not in old or _min(new[k])!=_min(old[k])]+[k for k in old if k not in new]\n", "    changed=[k for k in new if k not in old or _min(new[k])!=_min(old[k])]+[k for k in old if k not in new]\n    assert kind in ('click','type') and target in old\n")
rep("    events=_mirror_events(old,new)\n", "    events=_mirror_events(old,new)\n    if kind=='click' and target!='agree':raise InvalidInput('unknown click target')\n")
rep("    for e in t['events']:\n            if not isinstance(e,Mapping)", "    seen=set()\n        for e in t['events']:\n            if not isinstance(e,Mapping)")
rep("            _rect(e.get('rect_px'))\n        state=_apply_delta", "            _rect(e.get('rect_px'))\n            if e['eid'] in seen:raise InvalidInput('duplicate_eid_in_tick')\n            seen.add(e['eid'])\n        state=_apply_delta")
# ROI budget: limit changes before every OCR call; initial partial must not leak any successful batch.
rep("            # Retain matching existing EID; changed fixture slot counts as appearance only on first frame.\n            calls+=1\n            if calls>max_roi:over_budget=True;break\n", "            if calls>=max_roi:over_budget=True;break\n            calls+=1\n")
rep("        prev=fresh;actual=fresh;geo=(w,h);last_ts=ts\n", "        prev=fresh;actual=fresh;geo=(w,h);last_ts=ts\n        if len(prev)>1:pass\n")
# A missing OCR result should still leave prior label at region but last complete=False; second full frame
# explicit removed_ids should build fresh from baseline without new OCR: only local cache retained.
rep("        if failed:events=[];fresh=actual # complete=false invalidates consumer, do not synthesize gone\n", "        if failed:events=[];fresh=copy.deepcopy(prev) # preserve last known data as untrusted cache, not a gone claim\n")
rep("        row=_delta(actual,fresh,ts,i+1,sum(labels[k][2]*labels[k][3] for k in (labels if full else affected))/(w*h));row['events']=events\n", "        row=_delta(actual if not failed else prev,fresh,ts,i+1,sum(labels[k][2]*labels[k][3] for k in (labels if full else affected))/(w*h));row['events']=events\n")
# Don't refresh prior cache when complete=false: previous stays actual known. next retry can remove.
rep("        prev=fresh;actual=fresh;geo=(w,h);last_ts=ts\n", "        prev=fresh;actual=fresh if not failed else actual;geo=(w,h);last_ts=ts\n")
p.write_text(s,encoding='utf8');print('receipt and counters/validations patched')
