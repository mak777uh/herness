p=r'C:\111\herness\core\task_protocol.py'
s=open(p,encoding='utf-8').read()
old='''            if "ui_evidence" in result:
                task.ui_evidence = result.get("ui_evidence")
            task.verdict = result.get("verdict")'''
assert s.count(old)==1, s.count(old)
new='''            if "ui_evidence" in result:
                task.ui_evidence = result.get("ui_evidence")
            # T-359: allow closing a legacy task by classifying agent_impact in the finish result
            if "agent_impact" in result:
                task.agent_impact = result.get("agent_impact")
                task.agent_note = result.get("agent_note")
                task.agent_evidence = result.get("agent_evidence")
            task.verdict = result.get("verdict")'''
s=s.replace(old,new)
# Move _require_agent_classified check after applying fields: remove early call in finish
old2='        _require_ui_classified(task, "finish")\n        _require_agent_classified(task, "finish")\n        if not isinstance(result, dict):'
assert s.count(old2)==1
s=s.replace(old2,'        _require_ui_classified(task, "finish")\n        if not isinstance(result, dict):')
old3='''            if task.verdict == "PASS" and task.ui_impact == "yes":
                require_t377_pass(task.ui_evidence)
            task.validate()'''
assert s.count(old3)==1
s=s.replace(old3,'''            # T-359: after applying explicit result classification, unknown remaining → blocked.
            if task.agent_impact == "unknown" and "agent_impact" not in result:
                _require_agent_classified(task, "finish")
            if task.verdict == "PASS" and task.ui_impact == "yes":
                require_t377_pass(task.ui_evidence)
            task.validate()''')
open(p,'w',encoding='utf-8',newline='\n').write(s)
print('ok')
