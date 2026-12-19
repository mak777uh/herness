p=r'C:\111\herness\core\task_protocol.py'
s=open(p,encoding='utf-8').read()
a=s.index('            _t377_issues = ui_acceptance_levels_missing(self.ui_evidence or "")')
b=s.index('        if self.plan is not None:',a)
s=s[:a]+'            # T-377 gate применяется только при новом закрытии PASS (finish/submit) через require_t377_pass;\n            # общий validate() при загрузке доски/архива исторические PASS не перепроверяет (обратная совместимость).\n'+s[b:]
anchor="def _text(value: object, where: str) -> str:"
assert s.count(anchor)==1
helper="""def require_t377_pass(ui_evidence: str | None) -> None:
    \"\"\"T-377: проверка только при новом закрытии PASS (finish/submit); исторические задачи не перепроверяются.\"\"\"
    issues = ui_acceptance_levels_missing(ui_evidence or "")
    if issues:
        raise TaskProtocolError("T-377: ui_evidence PASS неполный: " + "; ".join(issues))


"""
s=s.replace(anchor,helper+anchor)
old_finish='''            self.updated_at = utc_now()
            task.validate()
        except Exception:
            # T-417/F-08: restore every field'''
assert s.count(old_finish)==1, s.count(old_finish)
s=s.replace(old_finish,'''            self.updated_at = utc_now()
            if task.verdict == "PASS" and task.ui_impact == "yes":
                require_t377_pass(task.ui_evidence)
            task.validate()
        except Exception:
            # T-417/F-08: restore every field''')
i=s.index("    def submit(self, task_id: str, owner: str, result: dict) -> Task:")
j=s.index("task.validate()", i)
s=s[:j]+'if task.verdict == "PASS" and task.ui_impact == "yes":\n                require_t377_pass(task.ui_evidence)\n            '+s[j:]
open(p,'w',encoding='utf-8',newline='\n').write(s)
print("ok")
