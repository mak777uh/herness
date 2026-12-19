p=r'C:\111\herness\core\task_protocol.py'
s=open(p,encoding='utf-8').read()
old='''            _t377_issues = ui_acceptance_levels_missing(self.ui_evidence or "")
            if _t377_issues:
                raise TaskProtocolError(f"{self.id}: ui_evidence PASS неполный: " + "; ".join(_t377_issues))'''
assert s.count(old)==1
new='''            # T-377: применяется только к новым закрытиям/проверкам (finished_at позже введения gate 2026-12-19T12:00:00Z);
            # исторические PASS-задачи до T-377 не перепроверяются на загрузке архива/доски (иначе ломается load).
            _t377_cutoff = "2026-12-19T12:00:00"
            _t377_recent = (str(self.finished_at or "") >= _t377_cutoff) or (str(self.submitted_at or "") >= _t377_cutoff)
            if _t377_recent:
                _t377_issues = ui_acceptance_levels_missing(self.ui_evidence or "")
                if _t377_issues:
                    raise TaskProtocolError(f"{self.id}: ui_evidence PASS неполный: " + "; ".join(_t377_issues))'''
s=s.replace(old,new)
open(p,'w',encoding='utf-8',newline='\n').write(s)
print("cutoff ok")
