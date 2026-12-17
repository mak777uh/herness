from pathlib import Path
for p in [Path(r'C:\111\herness\lab\reports\T-311-S0-LIVE-BASELINE-20261218.md'), Path(r'C:\111\herness\lab\tasks\T-311-evidence\REPORT.md')]:
    s=p.read_text(encoding='utf-8')
    s=s.replace('`core-rs/boot`','core-rs/boot')
    s=s.replace('`lab/tasks/T-311-evidence/`','lab/tasks/T-311-evidence/')
    s=s.replace('`lab/tasks/T-311-evidence/baseline-prereg.json`','lab/tasks/T-311-evidence/baseline-prereg.json')
    s=s.replace('`lab/reports/T-311-S0-LIVE-BASELINE-20261218.md/.json`','lab/reports/T-311-S0-LIVE-BASELINE-20261218.md/.json')
    p.write_text(s,encoding='utf-8'); print('fixed',p)
