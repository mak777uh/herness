from pathlib import Path
for base in (Path(r'C:\111\herness-lab'), Path(r'C:\111\herness')):
    for rel in ('GOAL.md','ROADMAP.md','STATE.md','STATUS.md','AUDIT-LOG.md','lab/reports/PLAN-AUDIT-20261217-T301.md'):
        p=base/rel
        if not p.exists(): continue
        s=p.read_text(encoding='utf-8')
        s2=s.replace('HP-21…HP-29','HP-21…HP-30').replace('HP-21…29','HP-21…HP-30').replace('HP-21…HP-30 (findings above)','HP-21…HP-30 (findings above)')
        if s2!=s: p.write_text(s2,encoding='utf-8'); print('fixed',p)
