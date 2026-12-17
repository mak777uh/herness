from pathlib import Path
import re
for p in [Path(r'C:\111\herness\docs\AUDIT-2-P0-NOTES.md'), Path(r'C:\111\herness\lab\reports\T-305-AUDIT2-P0-FIXES.md'), Path(r'C:\111\herness\lab\tasks\T-305-evidence\REPORT.md')]:
    s=p.read_text(encoding='utf-8')
    s2=re.sub(r'`([^`]*(?:lab/|docs/|reports/)[^`]*)`', r'\1', s)
    if s2!=s: p.write_text(s2,encoding='utf-8'); print('fixed',p)
