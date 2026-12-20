import re, os
r=r'C:\111\herness'
s=open(os.path.join(r,'README.md'),encoding='utf-8').read()
for name in ('AGENT-VIEW-PLAIN-RU.md','AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md','AGENT-VIEW-R3-PLAIN-RU.md','T-569-PLAIN-RU.md'):
    print(name, 'in README:', name in s, 'exists:', os.path.exists(os.path.join(r,'docs','nexus',name)) or os.path.exists(os.path.join(r,'lab','reports',name)))
for m in re.finditer(r'\[([^\]]+)\]\(([^)]+)\)', s):
    if 'nexus' in m.group(2) or 'PLAIN' in m.group(2): print('LINK', m.group(1)[:40], '->', m.group(2))
