"""T-620 equal-field comparison. Normalized all full states include same 5 fields per element
and rev/cursor/focus/opaque_count/simulated as terminal, without artificial JSON whitespace.
Changes the original measurement baseline, so old baseline is retained separately and report updated.
"""
from pathlib import Path
import hashlib,json,sys
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-620-evidence';sys.path.insert(0,str(r));from tools import av_screen_terminal as t
m=json.loads((e/'measurements.json').read_text(encoding='utf8'));alpha={}
for name,rows in m.items():
    raw=(e/f'{name}-json.txt').read_text(encoding='utf8').splitlines();out=[]
    for row,line in zip(rows,raw):
        state=json.loads(line)
        # Canonical state same attributes as parsed terminal rows: default 'element' is represented
        # once in all records; explicit enabled from the state is retained by _normalize, not invented.
        vals=[t._normalize({'elements':{k:v for k,v in state.items()}})[k] for k in sorted(state)] if False else []
        key='normalized_json_bytes';oldkey='raw_mock_json_bytes'
        if oldkey not in row:row[oldkey]=row['full_json_bytes'];row['raw_mock_json_est']=row['full_json_est']
        el={}
        for k,v in state.items():
            w={'eid':v['eid'],'text':v['text'],'rect_px':v['rect_px'],'source':v['source'],'conf':v['conf'],'role':v.get('role','element')}
            if 'enabled' in v:w['enabled']=v['enabled']
            el[k]=w
        obj={'schema':'agentview.terminal-state-comparison.v1','rev':row['state']['rev'],'cursor':'-','focus':'-','opaque_count':0,'simulated':True,'elements':el}
        encoded=json.dumps(obj,ensure_ascii=False,separators=(',',':'));out.append(encoded);row['screen_bytes']=len(row['text'].encode('utf8'));row['screen_est']=t.token_estimate(row['text']);row['delta_bytes']=len(row['delta'].encode('utf8'));row['delta_est']=t.token_estimate(row['delta']);row['full_json_bytes']=len(encoded.encode('utf8'));row['full_json_est']=t.token_estimate(encoded)
    (e/f'{name}-normalized-json.txt').write_text('\n'.join(out)+'\n',encoding='utf8',newline='\n')
(e/'measurements.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print([(k,[(x['screen_bytes'],x['full_json_bytes'],x['delta_bytes'],x['event_json_bytes'],x['screen_est'],x['full_json_est']) for x in v]) for k,v in m.items()])
print('sum',[(k,sum(x['screen_bytes'] for x in v),sum(x['full_json_bytes'] for x in v),sum(x['screen_est'] for x in v),sum(x['full_json_est'] for x in v)) for k,v in m.items()])
