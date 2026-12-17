from pathlib import Path
import re
for p in [Path(r'C:\111\herness\lab\reports\AUDIT-INTEGRATION-T304-20261217.md'), Path(r'C:\111\herness\lab\tasks\T-304-evidence\REPORT.md')]:
    s=p.read_text(encoding='utf-8')
    s2=re.sub(r'`([^`]*(?:lab/|reports/|AUDIT-)[^`]*)`', r'\1', s)
    if s2!=s: p.write_text(s2,encoding='utf-8'); print('unbacktick',p)
