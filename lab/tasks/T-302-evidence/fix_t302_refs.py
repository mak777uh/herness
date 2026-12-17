from pathlib import Path
import re, shutil
R=Path(r'C:\111\herness'); ev=R/'lab/tasks/T-302-evidence'
shutil.copy2(R/'lab/tasks/T-301-evidence/test-webfetch.log', ev/'test-webfetch.log')
for p in [R/'lab/reports/AUDIT-2-CODE-SECURITY-20261217.md', ev/'REPORT.md']:
    s=p.read_text(encoding='utf-8')
    s2=re.sub(r'`([^`]*(?:lab/|docs/|reports/)[^`]*)`', r'\1', s)
    if s2!=s: p.write_text(s2,encoding='utf-8'); print('fixed',p)
