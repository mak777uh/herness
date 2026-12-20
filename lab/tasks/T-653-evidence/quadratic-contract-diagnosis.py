from pathlib import Path
import copy,json,sys,traceback
r=Path(r'C:\111\herness');sys.path.insert(0,str(r));from tools import av_shell_smoke as s
x=json.loads((r/'lab/tasks/T-651-evidence/run/report.json').read_text(encoding='utf8'));print('report counts',x.get('event_counts'),'keys related',[(k,v) for k,v in x.items() if 'count' in k or 'event' in k]);print('firstrows',list(x['frames'][0]),x['frames'][0].keys());a=[json.loads(l) for l in (r/'lab/tasks/T-651-evidence/run/events.jsonl').read_text(encoding='utf8').splitlines()];tr=x['trace'];print('full events',a[0],tr[0]['events'][0]);print('same',a[0]['frame']==tr[0]['frame'] and all(a[0].get(k)==v for ev in tr[0]['events'] for k,v in a[0].items() if k not in ('frame','phase')))
print('frame1 events',[(e['type'],e['eid']) for e in a if e['frame']==1],[(e['type'],e['eid']) for e in tr[1]['events']])
# manually call report-only validator and show full exception
b=json.loads((r/'lab/tasks/T-635-evidence/run/task-report.json').read_text(encoding='utf8'));c=copy.deepcopy(b);c['frames'][0]['changed']=True;c['frames'][0]['changed_tiles']=[{'x':0,'y':0,'w':1,'h':1}];print('635 duplicate change result',s.validate_contract(c,'task'))
