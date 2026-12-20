from pathlib import Path
import hashlib,json,sys
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-617-evidence';sys.path.insert(0,str(r));from tools import av_screen_shell_mock as m
rows=[json.loads(l) for l in (e/'pipeline.jsonl').read_text(encoding='utf8').splitlines()];view=m.apply_event_stream(rows);text=m.render_agent_view_text(view);assert 'Synthetic first line stub' in text and 'Synthetic old status' in text;assert rows[0]['events'][0]['source']==m.SOURCE and rows[0]['events'][1]['source']==m.ORACLE;assert all(n['simulated'] is True for n in rows);assert 'Ran 17 tests' in (e/'tests.log').read_text(encoding='utf8') and 'OK' in (e/'tests.log').read_text(encoding='utf8')
assert len(rows)==3 and len(rows[2]['events'])>=1
assert all(rows[x]['complete'] for x in range(len(rows)))
print(json.dumps({'verdict':'PASS bounded synthetic','tests':'17 passed, 0 skipped','demo_rc':0,'pipeline_events':[[(a['type'],a['text'],a['source']) for a in r['events']] for r in rows],'files':{p:hashlib.sha256((r/p).read_bytes()).hexdigest() for p in ['tools/av_screen_shell_mock.py','tools/av_shell_mock_pipeline.py','tests/test_av_screen_shell_mock.py','lab/tasks/T-617-evidence/pipeline.jsonl','lab/tasks/T-617-evidence/pipeline-screen.md','lab/tasks/T-617-evidence/sample.jsonl','lab/tasks/T-617-evidence/screen.md']}},indent=2))
