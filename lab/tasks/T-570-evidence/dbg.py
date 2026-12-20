import re
s=open(r'C:\111\herness\docs\nexus\AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md',encoding='utf-8').read()
for m in re.finditer(r'(?<!\\)\]\(([^)\n]+)\)', s):
    t=m.group(1); print(repr(t[:60]))
