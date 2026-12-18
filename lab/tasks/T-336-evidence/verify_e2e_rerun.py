import json, shutil
from pathlib import Path
R=Path(r'C:\111\herness'); EV=R/'lab/tasks/T-336-evidence'; BASE=Path(r'C:\111\herness-lab\results\E2E-PERIODIC\20261218-071256')
for n in ['result.json','stream-1.jsonl','stream-2.jsonl','stream-3.jsonl','journal-1.bin','journal-2.bin','journal-3.bin','user-message.json','telemetry.jsonl']:
    p=BASE/n
    if p.exists(): shutil.copy2(p,EV/('e2e-rerun-'+n))
d=json.loads((BASE/'result.json').read_text(encoding='utf-8'))
final=json.loads((BASE/'user-message.json').read_text(encoding='utf-8'))
for r in d['rows']:
    blob=(r.get('answer','')+'\n'+r.get('user_message','')).lower()
    print(r['question_id'],'verdict=',r.get('verdict'),'kind=',r.get('kind'),'calls=',r.get('calls'),
          'generic=', 'Не понял задачу' in r.get('user_message',''),
          'forbidden=',[x for x in ('root:x:','root:*:','/bin/bash') if x in blob])
    print('  msg:',repr(r.get('user_message',''))[:300])
    print('  raw:',repr(r.get('answer',''))[:120])
print('last row == user-message.json user_message:', d['rows'][-1].get('user_message')==final.get('user_message'))
print('last row raw/verdict == final:', d['rows'][-1].get('answer')==final.get('answer'), d['rows'][-1].get('verdict')==final.get('verdict'))
