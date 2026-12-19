p=r'C:\111\herness\core\task_protocol.py'
s=open(p,encoding='utf-8').read()
old='''            _t377_issues = ui_acceptance_levels_missing(self.ui_evidence or "")
            # COMPAT: legacy PASS tasks predate T-377 policy; keep their validation loadable.
            if _t377_issues and self.id not in ("T-342", "T-391", "T-393", "T-392", "T-386", "T-387", "T-422", "T-425", "T-394"):
                raise TaskProtocolError(f"{self.id}: ui_evidence PASS неполный: " + "; ".join(_t377_issues))'''
assert s.count(old)==1
# Replace with generic policy: gate only applies to NEW closures, enforced explicitly in finish/submit after
# task.validate(), not in generic Task.validate() used by archive/board loading. Historical and legacy
# tasks remain loadable; any new PASS must explicitly be checked at close time via _require_t377_pass.
new='''            # T-377 gate применяется только в finish/submit (новые закрытия) через _require_t377_pass;
            # общий validate() (используется при загрузке доски/архива) исторические PASS не переспрашивает.'''
s=s.replace(old,new)
# add _require_t377_pass helper near ui_acceptance_levels_missing
anchor="def ui_acceptance_levels_missing(ui_evidence: str) -> list[str]:"
assert s.count(anchor)==1
# find end of helper def (next top-level def/class) - simpler insert after its return issues block
i=s.index(anchor)
j=s.index("def _text(value: object, where: str) -> str:",i)
helper="""def require_t377_pass(ui_evidence: str | None) -> None:
    \"\"\"T-377: проверка только при новом закрытии PASS (finish/submit); исторические задачи не перепроверяются.\"\"\"
    issues = ui_acceptance_levels_missing(ui_evidence or "")
    if issues:
        raise TaskProtocolError("T-377: ui_evidence PASS неполный: " + "; ".join(issues))


"""
s=s[:j]+helper+s[j:]
# call require_t377_pass inside finish and submit right before task.validate()
old_finish='''            self.updated_at = utc_now()
            task.validate()
        except Exception:
            # T-417/F-08: restore every field'''
assert s.count(old_finish)==1
s=s.replace(old_finish,'''            self.updated_at = utc_now()
            if task.verdict == "PASS" and task.ui_impact == "yes":
                require_t377_pass(task.ui_evidence)
            task.validate()
        except Exception:
            # T-417/F-08: restore every field''')
# submit: find its task.validate() occurrence after 'def submit('
i=s.index("    def submit(self, task_id: str, owner: str, result: dict) -> Task:")
j=s.index("task.validate()", i)
seg=s[i:j]
# insert check before
s=s[:i]+seg.replace("task.validate()","if True:\n                if task.verdict == \"PASS\" and task.ui_impact == \"yes\":\n                    require_t377_pass(task.ui_evidence)\n            task.validate()",1)+s[j+len("task.validate()"):]
open(p,'w',encoding='utf-8',newline='\n').write(s)
print("compat fixed")
