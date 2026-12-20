"""T-653 focused on-artifact schema audit: inspect pairs and agent events as stored.
Check only declared structure / actual numeric invariants; does not prove attention/automation general.
No edits of evidence. Failed fields are explicit.
"""
from pathlib import Path
import json,types,sys
r=Path(r'C:\111\herness');sys.path.insert(0,str(r));from tools import av_shell_smoke as s
root=r/'lab/tasks';result={}
for key,rel,rule in [('631','T-631-evidence/run/action-report.json','action'),('635','T-635-evidence/run/task-report.json','task'),('646','T-646-evidence/run/report.json','shell_live'),('651','T-651-evidence/run/report.json','shell_warm')]:
    x=json.loads((root/rel).read_text(encoding='utf8'))
    try: detail=s.validate_contract(x,rule);result[key]=detail
    except Exception as ex:detail=type(ex).__name__+': '+str(ex);result[key]='FAIL '+detail
for rel in ('T-635-evidence/run/events.jsonl','T-651-evidence/run/events.jsonl','T-651-evidence/run/events.agent.jsonl'):
    dd=[json.loads(l) for l in (root/rel).read_text(encoding='utf8').splitlines() if l.strip()];print(rel,[(z.get('frame'),z.get('rem',None),list(z),list(z.get('events',[]))[:1]) for z in dd][:5]);print('length',len(dd))
x=json.loads((root/'T-636-evidence/attention-live.json').read_text(encoding='utf8'));print('attention',s.validate_attention(x)); rows=x['rows'];sums=x['summary'];print('pairs metrics',[(k,sum(bool(z.get(k)) for z in rows),sums.get(k)) for k in ('full_outer','B_outer','C_background_tiles','C_unknown_tiles','global_tiles','B_tiles','local_tiles')]);print('returned arrays',[(k,len(z['returned'])) for k in [] for z in rows[:2]]);print('schema results',result)
