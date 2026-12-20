"""T-617 save observed pipeline deltas and hash test/demo evidence."""
from pathlib import Path
import hashlib,json,sys
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-617-evidence';sys.path.insert(0,str(r));from tools import av_screen_shell_mock as m
rows=[json.loads(l) for l in (e/'pipeline.jsonl').read_text(encoding='utf8').splitlines()];print('pipeline events',[(t['ts'],[(a['eid'],a['text'],a['source']) for a in t['events']]) for t in rows]);view=m.apply_event_stream(rows);text=m.render_agent_view_text(view);assert 'Synthetic first line stub' in text and 'Synthetic old status' in text
assert rows[0]['events'][0]['source']==m.SOURCE and rows[0]['events'][1]['source']==m.ORACLE and rows[1]['events'][0]['type']=='changed' and rows[2]['events']==[]
assert all(n['simulated'] is True for n in rows)
log=(e/'tests.log').read_text(encoding='utf8');assert 'Ran 17 tests' in log and '\nOK\n' in log
body={'verdict':'PASS bounded synthetic','tests':'17 passed, 0 skipped','demo_rc':0,'pipeline_events':[[(a['type'],a['text'],a['source']) for a in r['events']] for r in rows],'files':{p:hashlib.sha256((r/p).read_bytes()).hexdigest() for p in ['tools/av_screen_shell_mock.py','tools/av_shell_mock_pipeline.py','tests/test_av_screen_shell_mock.py','lab/tasks/T-617-evidence/pipeline.jsonl','lab/tasks/T-617-evidence/pipeline-screen.md','lab/tasks/T-617-evidence/sample.jsonl','lab/tasks/T-617-evidence/screen.md']}}
(e/'final-evidence.log').write_text(json.dumps(body,indent=2)+'\n',encoding='utf8');print('17 tests no skips; final evidence written');print('view after ticks',text);print('pipeline file len',(e/'pipeline.jsonl').stat().st_size)
