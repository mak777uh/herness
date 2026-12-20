"""Correct published comparison baselines: terminal renders only available attributes. For fair
byte/token check, JSON comparison should be renderer's normalized known elements+header, not raw
mock state withholding rendered attrs. Keep original raw-state figures separate in a dated note."""
from pathlib import Path
import json
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-620-evidence';m=json.loads((e/'measurements.json').read_text(encoding='utf8'))
# derive exact encoded state comparison from saved evidence and terminal parse; no hidden input fields.
import sys;sys.path.insert(0,r);from tools import av_screen_terminal as t
for name,rows in m.items():
    raw=(e/f'{name}-json.txt').read_text(encoding='utf8').splitlines()
    for row,line in zip(rows,raw):
        state=json.loads(line)
        canonical={'schema':'terminal-comparison-normalized-state','rev':row['state']['rev'],'cursor':'-','focus':'-','opaque_count':0,'simulated':True,'elements':state}
        txt=json.dumps(canonical,ensure_ascii=False,separators=(',',':'));row['raw_source_full_json_bytes']=row['full_json_bytes'];row['raw_source_full_json_est']=row['full_json_est'];row['full_json_bytes']=len(txt.encode('utf8'));row['full_json_est']=t.token_estimate(txt)
        # Preserve raw artifact; new normalized JSON dump is the control used in comparisons.
        (e/f'{name}-normalized-json.txt').open('a',encoding='utf8',newline='\n').write(txt+'\n')
        assert len(txt.encode('utf8'))>=row['screen_bytes'] # same known fields, byte expansion on records
(e/'measurements.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print([(k,[(h['screen_bytes'],h['full_json_bytes'],h['delta_bytes'],h['event_json_bytes'],h['screen_est'],h['full_json_est']) for h in v]) for k,v in m.items()])
print('screenshot byte totals',[(k,sum(x['screen_bytes'] for x in v),sum(x['full_json_bytes'] for x in v),[sum(x[field] for x in v) for field in ('screen_est','full_json_est')]) for k,v in m.items()])
