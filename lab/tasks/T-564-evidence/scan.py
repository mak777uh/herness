import re
s=open(r'C:\111\herness\docs\nexus\AGENT-VIEW-TASK-SPEC.md',encoding='utf-8').read()
for kw in ('Role','state','bounds','ancestry','freshness','UnknownItem','schema','herness.agent-view','declared_actions','invariants'):
    i=s.find(kw); print('---',kw,i); print(s[max(0,i-120):i+260].replace('\n',' ') if i>=0 else '')
s2=open(r'C:\111\herness\docs\nexus\NEXUS-02-SKETCH.md',encoding='utf-8').read()
print('=== SKETCH len', len(s2)); print(s2[:1500])
