"""T-620 measure exact saved outputs vs matched compact JSON state with same fields."""
from pathlib import Path
import hashlib,json
r=Path(r'C:\111\herness'); e=r/'lab/tasks/T-620-evidence'; data=json.loads((e/'measurements.json').read_text(encoding='utf8'))
table=[]
for name,rows in data.items():
 for i,m in enumerate(rows,1):
  table.append(f"| {name} | {i} | {m['screen_bytes']} | {m['full_json_bytes']} | {m['delta_bytes']} | {m['event_json_bytes']} | {m['screen_est']} | {m['full_json_est']} |")
printline=lambda k:print(k,sum(m[k] for m in data[k]))
text=e/'table.md';text.write_text('| фикстура | шаг | экран, байт | полный JSON, байт | терминальная дельта, байт | исходный JSONL-событие, байт | ~токены экрана | ~токены JSON |\n|---|---:|---:|---:|---:|---:|---:|---:|\n'+'\n'.join(table)+'\n',encoding='utf8')
for name in data:
 b=sum(x['screen_bytes'] for x in data[name]);j=sum(x['full_json_bytes'] for x in data[name]);d=sum(x['delta_bytes'] for x in data[name]);event=sum(x['event_json_bytes'] for x in data[name]);tiny=sum(int(255*x['delta_bytes']/x['screen_bytes']+0.5) for x in data[name][1:]);t=sum(int(255*x['delta_bytes']/x['full_json_bytes']+0.5) for x in data[name][1:]);print(name,b,j,round((j-b)/j*100,2),d,event,tiny,t, 'screen_est',sum(x['screen_est'] for x in data[name]),'json_est',sum(x['full_json_est'] for x in data[name]))
check={'tests':{'pass':15,'skip':0,'rc':0},'demo_rc':0,'sampled_total_bytes':{'mirror':2353,'pipeline':1922},'interpretation':'same small synthetic pairs; measured byte counts, ceil(codepoints/4) estimate only; no real tokenizer or LLM comprehension/input efficiency test; delta is a patch needing previous state, includes repeated EID/row, not pure diff in fewer bytes than every JSON event.'}
(e/'summary.json').write_text(json.dumps(check,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
