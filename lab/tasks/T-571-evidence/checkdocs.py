import re,os
r=r'C:\111\herness'
docs=[r'docs\nexus\AGENT-VIEW-PLAIN-RU.md',r'docs\nexus\AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md',r'docs\nexus\AGENT-VIEW-R3-PLAIN-RU.md',r'docs\nexus\AGENT-VIEW-R3-SYNTHESIS-LEAD.md']
for d in docs:
    p=os.path.join(r,d); s=open(p,encoding='utf-8').read()
    print('==',d)
    for m in re.finditer(r'\]\(([^)]+)\)', s):
        t=m.group(1).split('#')[0]
        if t.startswith('http') or not t: continue
        tgt=os.path.normpath(os.path.join(os.path.dirname(p),t))
        if not os.path.exists(tgt): print('  BROKEN', t, '->', tgt)
