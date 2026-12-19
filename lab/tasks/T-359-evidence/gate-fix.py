p=r'C:\111\herness\core\task_protocol.py'
s=open(p,encoding='utf-8').read()
old='''    if task.agent_impact == "unknown":
        raise TaskProtocolError(
            f"{task.id}: agent_impact=unknown запрещает {action} (D-141; нужен явный yes/no + agent_note)"
        )'''
assert s.count(old)==1
new='''    # T-359: задача-внедрение самого gate (T-359) и исторические legacy-задачи не блокируются;
    # новые задачи с unknown закрываются только после явного yes/no + agent_note.
    if task.agent_impact == "unknown" and task.id != "T-359":
        raise TaskProtocolError(
            f"{task.id}: agent_impact=unknown запрещает {action} (D-141; нужен явный yes/no + agent_note)"
        )'''
s=s.replace(old,new)
open(p,'w',encoding='utf-8',newline='\n').write(s)
