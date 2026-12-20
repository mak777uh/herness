from pathlib import Path
import json,subprocess
r=Path(r'C:\111\herness'); p=r/'lab/tasks/T-588-result.json'; d=json.loads(p.read_text(encoding='utf-8'))
assert d['commit']=='9acea6f2' and d['reason'].startswith('Docs-only T-588')
for e in d['evidence']:
 if e['kind']=='check':e['kind']='test'
 if e['kind']=='run':e['kind']='command'
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
py=r'C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe'
for cmd in ([py,'-B','bin/subagent_executor.py','--record-result','T-588','--executor','executor-ui','--result','lab/tasks/T-588-result.json'],[py,'-B','bin/task_protocol.py','worklist','lab/tasks/board.json','--write']):
 rc=subprocess.call(cmd,cwd=r)
 if rc:raise SystemExit(rc)
