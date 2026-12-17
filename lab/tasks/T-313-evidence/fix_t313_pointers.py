from pathlib import Path
p=Path(r'C:\111\herness\lab\reports\T-313-ACTIVE-ENFORCEMENT-COVERAGE.md')
s=p.read_text(encoding='utf-8')
for x in ['`research/outputs/enforcement-active-coverage.json`','`lab/reports/T-313-ACTIVE-ENFORCEMENT-COVERAGE.json`','`lab/tasks/T-313-evidence/`']:
    s=s.replace(x,x.strip('`'))
p.write_text(s,encoding='utf-8')
print('fixed')
