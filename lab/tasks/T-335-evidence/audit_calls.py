import json, re, sys
from pathlib import Path
ROOT=Path(r'C:\111\herness'); sys.path.insert(0,str(ROOT))
from bin import accept, room_ui, telemetry

def stream_counts(p: Path):
    c={}
    if not p.exists(): return c, []
    for line in p.read_text(encoding='utf-8').splitlines():
        try: e=json.loads(line)
        except Exception: continue
        c[e.get('type','?')]=c.get(e.get('type','?'),0)+1
    return c,[]

def journal_counts(p: Path):
    c={}
    if not p.exists(): return c
    try: rec,_,_=accept.parse_journal(p.read_bytes())
    except Exception: return {'parse_error':1}
    for k,v in accept.events(rec): c[k]=c.get(k,0)+1
    return c

rows=[]
# T-288/T-292 per-question fixtures
for label,base in [('T-288',ROOT/'lab/tasks/T-288-evidence/per-question'),('T-292',ROOT/'lab/tasks/T-292-evidence/per-question')]:
    if not base.exists(): continue
    for rp in sorted(base.glob('row-U*.json')):
        row=json.loads(rp.read_text(encoding='utf-8'))
        u=rp.stem.replace('row-','')
        jc=journal_counts(base/f'journal-{u}.bin'); sc,_=stream_counts(base/f'stream-{u}.jsonl')
        rows.append({'label':label,'id':u,'row_calls':row.get('calls'),'tele_calls':(row.get('telemetry') or {}).get('calls'),
                     'model_reply':jc.get('model/reply',0),'usage':jc.get('usage',0),'tool_call':jc.get('tool/call',0),
                     'stream_llm':sc.get('llm_start',0),'stream_tool':sc.get('tool_call',0),'stream_usage':sc.get('usage',0),
                     'verdict':row.get('verdict'),'kind':row.get('kind')})
# T-334 raw journals with row result
base=Path(r'C:\111\herness-lab\results\E2E-PERIODIC\20261218-061013')
res=json.loads((base/'result.json').read_text(encoding='utf-8'))
for row in res['rows']:
    i=row['index']; jc=journal_counts(base/f'journal-{i}.bin'); sc,_=stream_counts(base/f'stream-{i}.jsonl')
    rows.append({'label':'T-334','id':row.get('question_id'),'row_calls':row.get('calls'),'tele_calls':(row.get('telemetry') or {}).get('calls'),
                 'model_reply':jc.get('model/reply',0),'usage':jc.get('usage',0),'tool_call':jc.get('tool/call',0),
                 'stream_llm':sc.get('llm_start',0),'stream_tool':sc.get('tool_call',0),'stream_usage':sc.get('usage',0),
                 'verdict':row.get('verdict'),'kind':row.get('kind')})
print('label id row_calls tel_calls model_reply usage tool_call stream_llm stream_tool stream_usage mismatch_stream_model')
for r in rows:
    print(r['label'],r['id'],r['row_calls'],r['tele_calls'],r['model_reply'],r['usage'],r['tool_call'],r['stream_llm'],r['stream_tool'],r['stream_usage'],r['stream_llm']!=r['model_reply'])
print('--- current room_ui/telemetry calls on journals with journal counts')
for r in rows:
    if r['label']=='T-334':
        base=Path(r'C:\111\herness-lab\results\E2E-PERIODIC\20261218-061013')
        idx=res['rows'][[x.get('question_id') for x in res['rows']].index(r['id'])]['index']
        j=base/f'journal-{idx}.bin'
    else:
        base=ROOT/f'lab/tasks/{r["label"]}-evidence/per-question'; j=base/f'journal-{r["id"]}.bin'
    print(r['label'],r['id'],'room_calls',room_ui.aggregate_metrics(j).get('calls'),'tel_calls_now',telemetry._usage_and_provider(j).get('calls'),'model_replies',r['model_reply'],'usage',r['usage'],'toolcalls',r['tool_call'])
