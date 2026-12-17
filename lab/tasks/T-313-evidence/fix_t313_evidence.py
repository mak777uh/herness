from pathlib import Path
p=Path(r'C:\111\herness\lab\tasks\T-313-evidence\REPORT.md')
s=p.read_text(encoding='utf-8')
s=s.replace('`lab/tasks/T-313-evidence/`','lab/tasks/T-313-evidence/')
s=s.replace('`research/outputs/enforcement-active-coverage.json`','research/outputs/enforcement-active-coverage.json')
p.write_text(s,encoding='utf-8'); print('fixed')
