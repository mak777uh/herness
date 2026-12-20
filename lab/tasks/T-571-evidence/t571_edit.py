p=r'C:\111\herness\README.md'
s=open(p,encoding='utf-8').read()
old='[сводка новой рамки](docs/nexus/AGENT-VIEW-R3-SYNTHESIS-LEAD.md)'
assert old in s
# append links at end of Agent-View paragraph line (find line containing это только замысел)
lines=s.split('\n')
for i,l in enumerate(lines):
    if 'Agent-View описывает окно как структурированный JSON-снимок' in l:
        add=' Простыми словами о контракте задачи, журнале состояния, независимой приёмке (Finish Gate) и вспомогательном AgentView: [контракт задачи простыми словами](docs/nexus/AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md); [направление R3 простыми словами](docs/nexus/AGENT-VIEW-R3-PLAIN-RU.md).'
        lines[i]=l.rstrip()+add
        break
s='\n'.join(lines)
open(p,'w',encoding='utf-8',newline='\n').write(s)
q=r'C:\111\herness\docs\nexus\AGENT-VIEW-PLAIN-RU.md'
t=open(q,encoding='utf-8').read()
if 'AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md' not in t:
    t=t.rstrip()+'\n\n## Ещё по теме (простыми словами)\n\n- [Task Contract, Task State Ledger, Finish Gate и AgentView](AGENT-VIEW-TASK-CONTRACT-PLAIN-RU.md) — как устроено управление результатом.\n- [Направление R3 простыми словами](AGENT-VIEW-R3-PLAIN-RU.md) — архитектурный обзор R3.\n- [Отчёт T-569](T-569-PLAIN-RU.md)\n'
    open(q,'w',encoding='utf-8',newline='\n').write(t)
print('edited')
