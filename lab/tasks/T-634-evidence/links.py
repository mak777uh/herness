import re
from pathlib import Path
p=Path(r'C:\111\herness\docs\nexus\AV-SHELL-SAFETY-R0.md'); s=p.read_text(encoding='utf-8')
for m in re.finditer(r'\]\(([^)]+)\)', s):
    t=m.group(1).split('#')[0]
    if t.startswith('http') or not t: continue
    print(repr(t), (p.parent/t).exists())
