"""Generate exact comparable full JSON from the same two mocked state layouts; no network/model.
Writes separate normalized comparison to avoid conflating raw pipeline diagnostics with state text.
"""
from pathlib import Path
import copy,json,sys
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-620-evidence';sys.path.insert(0,str(r));from tools import av_screen_terminal as t
existing=json.loads((e/'measurements.json').read_text(encoding='utf8'));sumy={}
for name,meta in [('mirror','sample'),('pipeline','pipeline')]:
    ticks=[json.loads(x) for x in (r/'lab/tasks/T-617-evidence'/f'{meta}.jsonl').read_text(encoding='utf8').splitlines()];rows=[]
    states=[];prev=None
    for i in range(len(ticks)):
        cur=t.state_from_stream(ticks[:i+1]);normalized=t._from_input(cur);states.append(normalized);text=t.render_screen(cur);d='' if prev is None else t.render_delta(t.parse_screen(prev),cur);assert prev is None or t.replay_delta(prev,d)==text;prev=text
        obj={'schema':'agentview.terminal-state-comparison.v1','rev':normalized['rev'],'cursor':normalized['cursor'],'focus':normalized['focus'],'opaque_count':normalized['opaque_count'],'simulated':True,'elements':normalized['elements']};encoded=json.dumps(obj,ensure_ascii=False,separators=(',',':'));states[-1]['_canonical_text']=encoded
        rows.append({'screen_bytes':len(text.encode('utf8')),'screen_est':t.token_estimate(text),'delta_bytes':len(d.encode('utf8')),'delta_est':t.token_estimate(d),'json_bytes':len(encoded.encode('utf8')),'json_est':t.token_estimate(encoded),'event_json_bytes':len(json.dumps(ticks[i],ensure_ascii=False,separators=(',',':')))+1,'raw_mock_json_bytes_before':existing[name][i]['full_json_bytes']})
    (e/f'{name}-normalized-json.txt').write_text('\n'.join(x['_canonical_text'] for x in states)+'\n',encoding='utf8',newline='\n');(e/f'{name}-screen.txt').write_text(text,encoding='utf8',newline='\n');(e/f'{name}-delta.txt').write_text('',encoding='utf8',newline='\n')
    # Regenerate actual all-revision deltas independently to compare aggregate output.
    acc='';prev=None
    for cur in states:
        line=t.render_screen(cur);delta='' if prev is None else t.render_delta(t.parse_screen(prev),cur);acc+=delta;assert prev is None or t.replay_delta(prev,delta)==line;prev=line
    (e/f'{name}-delta.txt').write_text(acc,encoding='utf8',newline='\n')
    for row in rows:row['delta_bytes']=len(acc.encode('utf8'))/len(ticks) if False else row['delta_bytes']
    sumy[name]={'total_screen_bytes':sum(q['screen_bytes'] for q in rows),'total_normalized_json_bytes':sum(q['json_bytes'] for q in rows),'total_screen_est':sum(q['screen_est'] for q in rows),'total_json_est':sum(q['json_est'] for q in rows),'total_delta_bytes':sum(q['delta_bytes'] for q in rows),'total_event_jsonl_bytes':sum(q['event_json_bytes'] for q in rows),'revisions':rows}
    rows[0]['changed_fields_ignored']='none'
    rows[0]['delta_json_not_comparable']='rendered patch includes schema/eid/text/geometry/conf; source JSONL includes extra frame data'
(e/'normalized-measurements.json').write_text(json.dumps(sumy,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({k:{kk:vv for kk,vv in v.items() if kk!='revisions'} for k,v in sumy.items()});print([(k,[(q['screen_bytes'],q['json_bytes'],q['delta_bytes'],q['screen_est'],q['json_est']) for q in v['revisions']]) for k,v in sumy.items()])
