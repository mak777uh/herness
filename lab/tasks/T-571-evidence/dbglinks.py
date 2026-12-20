import re
from pathlib import Path
ROOT=Path(r'C:\111\herness')
for doc in ['docs/nexus/AGENT-VIEW-PLAIN-RU.md','docs/nexus/AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md','docs/nexus/AGENT-VIEW-R3-PLAIN-RU.md']:
    p=ROOT/doc; s=p.read_text(encoding='utf-8')
    for m in re.finditer(r'\]\(([^)]+)\)', s):
        t=m.group(1).split('#')[0]
        if t.startswith('http') or not t: continue
        if not (p.parent/t).exists(): print('BROKEN',doc,repr(t))
