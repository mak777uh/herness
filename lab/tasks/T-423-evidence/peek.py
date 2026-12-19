import json
lines=open(r'C:\111\herness\lab\tasks\executor-assignments.jsonl',encoding='utf-8').read().strip().split('\n')
for ln in reversed(lines):
    e=json.loads(ln)
    if e.get('task_id')=='T-423': print(e.get('assignment_id'),e.get('status')); print(e.get('prompt','')[:1700]); break
