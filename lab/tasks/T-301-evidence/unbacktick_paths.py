from pathlib import Path
import re
for p in [Path(r'C:\111\herness\lab\reports\PLAN-AUDIT-20261217-T301.md'), Path(r'C:\111\herness\lab\reports\CELL-TOOLS-R1-RESEARCH-SPEC.md')]:
    s=p.read_text(encoding='utf-8')
    s2=re.sub(r'`([^`]*(?:lab/|reports/)[^`]*)`', r'\1', s)
    if s2!=s:
        p.write_text(s2,encoding='utf-8'); print('unbackticked',p)
