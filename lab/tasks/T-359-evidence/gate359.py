p=r'C:\111\herness\core\task_protocol.py'
s=open(p,encoding='utf-8').read()
anchor="def _require_ui_classified(task: Task, action: str) -> None:"
assert s.count(anchor)==1
helper='''def _require_agent_classified(task: Task, action: str) -> None:
    """T-359 D-141 domain gate: unknown agent_impact must not advance a task into active work."""
    if task.agent_impact == "unknown":
        raise TaskProtocolError(
            f"{task.id}: agent_impact=unknown запрещает {action} (D-141; нужен явный yes/no + agent_note)"
        )


'''
s=s.replace(anchor,helper+anchor)
# call in finish before mutating, alongside _require_ui_classified(task,'finish') line
old="        _require_ui_classified(task, \"finish\")\n        if not isinstance(result, dict):"
assert s.count(old)==1
s=s.replace(old,"        _require_ui_classified(task, \"finish\")\n        _require_agent_classified(task, \"finish\")\n        if not isinstance(result, dict):")
open(p,'w',encoding='utf-8',newline='\n').write(s)
print('gate ok')
