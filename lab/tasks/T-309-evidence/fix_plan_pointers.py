from pathlib import Path
import re
p=Path(r'C:\111\herness\docs\HERNESS-OPTIMAL-PLAN-2026-12-18.md')
s=p.read_text(encoding='utf-8')
s2=re.sub(r'`((?:lab/|reports/)[^`]*)`', r'\1', s)
if s2!=s:
    p.write_text(s2,encoding='utf-8'); print('unbackticked lab paths in docs plan')
