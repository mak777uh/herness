p=r'C:\111\herness\core\task_protocol.py'
s=open(p,encoding='utf-8').read()
i=s.index("    def finish(self, task_id: str, owner: str, result: dict) -> Task:")
j=s.index("    def submit(self, task_id: str, owner: str, result: dict) -> Task:")
seg=s[i:j]
old='''            if "ui_evidence" in result:
                task.ui_evidence = result.get("ui_evidence")
            task.verdict = result.get("verdict")'''
assert seg.count(old)==1
new='''            if "ui_evidence" in result:
                task.ui_evidence = result.get("ui_evidence")
            if "agent_impact" in result:
                task.agent_impact = result.get("agent_impact")
                task.agent_note = result.get("agent_note")
                task.agent_evidence = result.get("agent_evidence")
            task.verdict = result.get("verdict")'''
seg=seg.replace(old,new)
old2='        _require_ui_classified(task, "finish")\n        _require_agent_classified(task, "finish")\n        if not isinstance(result, dict):'
assert seg.count(old2)==1
seg=seg.replace(old2,'        _require_ui_classified(task, "finish")\n        if not isinstance(result, dict):')
old3='''            if task.verdict == "PASS" and task.ui_impact == "yes":
                require_t377_pass(task.ui_evidence)
            task.validate()'''
assert seg.count(old3)==1
seg=seg.replace(old3,'''            if task.agent_impact == "unknown" and "agent_impact" not in result:
                _require_agent_classified(task, "finish")
            if task.verdict == "PASS" and task.ui_impact == "yes":
                require_t377_pass(task.ui_evidence)
            task.validate()''')
s=s[:i]+seg+s[j:]
open(p,'w',encoding='utf-8',newline='\n').write(s)
print('ok')
