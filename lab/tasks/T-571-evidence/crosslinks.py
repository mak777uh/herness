import re
r=r'C:\111\herness'
for d in (r'C:\111\herness\docs\nexus\AGENT-VIEW-PLAIN-RU.md', r'C:\111\herness\docs\nexus\AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md', r'C:\111\herness\docs\nexus\AGENT-VIEW-R3-PLAIN-RU.md'):
    s=open(d,encoding='utf-8').read()
    hits=[k for k in ('AGENT-VIEW-PLAIN-RU.md','AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md','AGENT-VIEW-R3-PLAIN-RU.md','T-569-PLAIN-RU.md') if k in s]
    print(d.split('\\')[-1], 'links to:', hits)
