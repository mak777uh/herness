from pathlib import Path
files=[Path(r'C:\111\herness\lab\reports\PLAN-AUDIT-20261217-T301.md'),Path(r'C:\111\herness\lab\reports\CELL-TOOLS-R1-RESEARCH-SPEC.md'),Path(r'C:\111\herness\lab\tasks\T-301-evidence\REPORT.md'),Path(r'C:\111\herness\lab\tasks\t301_finalize.py'),Path(r'C:\111\herness\lab\tasks\T-301-evidence\claims-audit.json')]
for p in files:
    if not p.exists(): continue
    s=p.read_text(encoding='utf-8'); o=s
    for a,b in [('task-98…task-104','task-98…task-106'),('task-98…104','task-98…106'),('task-98..104','task-98..106'),('104 total','106 total'),('task-98…104','task-98…106'),('task-98..104','task-98..106')]: s=s.replace(a,b)
    if s!=o: p.write_text(s,encoding='utf-8'); print('fixed',p)
# add task-105/106 to claims-audit queue_new and D-108 note via JSON
import json
p=Path(r'C:\111\herness\lab\tasks\T-301-evidence\claims-audit.json'); d=json.loads(p.read_text(encoding='utf-8'))
for q in ['task-105','task-106']:
    if q not in d.get('queue_new',[]): d.setdefault('queue_new',[]).append(q)
d['d108']='owner candidate audit H1–H10 + 8 moves registered as claims-to-verify; numbers to T-302 Audit 2; architecture/order T-303; integration T-304; 0/8 stale vs current confirmed 3/8'
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
# lab docs quick refs
for fn in ['GOAL.md','ROADMAP.md','STATE.md','STATUS.md','AUDIT-LOG.md']:
    p=Path(r'C:\111\herness-lab')/fn
    if not p.exists(): continue
    s=p.read_text(encoding='utf-8'); o=s
    for a,b in [('task-98…task-104','task-98…task-106'),('task-98…104','task-98…106'),('task-98..104','task-98..106')]: s=s.replace(a,b)
    if s!=o: p.write_text(s,encoding='utf-8'); print('fixed lab',p)
