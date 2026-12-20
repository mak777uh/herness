"""Patch the T-569 test reference rc only, then record it."""
from pathlib import Path
import hashlib, json, subprocess
r = Path(r'C:\111\herness')
p = r/'lab/tasks/T-569-result.json'
d = json.loads(p.read_text(encoding='utf-8'))
assert d['reason'].startswith('Docs-only T-569')
assert d['verdict']=='PASS'
assert any(e['kind']=='report' and e['ref']=='lab/reports/T-569-PLAIN-RU.md' for e in d['evidence'])
d['commit'] = '476b1570'
test_log = r/'lab/tasks/T-569-evidence/t564-regression.txt'
assert 'Ran 1 test' in test_log.read_text(encoding='utf-8') and 'OK' in test_log.read_text(encoding='utf-8')
for e in d['evidence']:
    if e['kind']=='test':
        assert e['ref']=='lab/tasks/T-569-evidence/t564-regression.txt'
        e['rc'] = 0
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('result sha', hashlib.sha256(p.read_bytes()).hexdigest())
raise SystemExit(subprocess.call([r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe', '-B', 'bin/subagent_executor.py', '--record-result', 'T-569', '--executor', 'executor-ui', '--result', 'lab/tasks/T-569-result.json'], cwd=str(r)))
