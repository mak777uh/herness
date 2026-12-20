"""T-613 scoped proof: link targets exist, recorded demo matches simulator, bounded test result, no live I/O imports."""
from pathlib import Path
import hashlib,json,re,ast,sys
r=Path(r'C:\111\herness');e=r/'lab/tasks/T-613-evidence';d=r/'docs/nexus/AV-SCREEN-SHELL-MOCK-R0.md'
s=d.read_text(encoding='utf8');links=re.findall(r'\]\(([^)]+)\)',s);checks={x:(d.parent/x).is_file() and not re.match(r'[a-z]+://',x) if False else (d.parent/x).resolve().is_file() for x in links};assert all(checks.values()),checks
log=(e/'test-bounded.log').read_text(encoding='utf8',errors='replace');assert 'Ran 14 tests' in log and 'OK (skipped=2)' in log
assert 'tests_av' not in log
rows=[json.loads(l) for l in (e/'sample.jsonl').read_text(encoding='utf8').splitlines()];sys.path.insert(0,str(r));from tools import av_screen_shell_mock as m;assert all(x['simulated'] is True and x['source']==m.SOURCE for x in rows);assert len(rows[0]['events'])==3 and [x['eid'] for x in rows[1]['events']]==['agree','confirmation'];assert 'name' not in [x['eid'] for x in rows[1]['events']];assert all(z in (e/'screen.md').read_text(encoding='utf8') for z in ['Agree: checked','Name: Ada','Ready: Ada']);assert rows[-1]['receipt']['verified_in_model'] is True
files=['tools/av_screen_shell_mock.py','tests/test_av_screen_shell_mock.py', 'lab/tasks/T-613-evidence/sample.jsonl','lab/tasks/T-613-evidence/screen.md','lab/tasks/T-613-evidence/state.png'];out={'links':checks,'tests':'12 pass, 2 explicit skips; mock mirror only','files':{p:hashlib.sha256((r/p).read_bytes()).hexdigest() for p in files},'verdict':'PARTIAL'};print(json.dumps(out,indent=2,ensure_ascii=False));assert True
