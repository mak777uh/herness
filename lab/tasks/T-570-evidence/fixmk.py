p=r'C:\111\herness\lab\tasks\T-570-evidence\mkres570.py'
s=open(p,encoding='utf-8').read()
s=s.replace('task_contract {intent, constraints, preconditions, success, reversibility, evidence_class_required observed}','task_contract intent/constraints/preconditions/success/reversibility/evidence_class_required observed')
open(p,'w',encoding='utf-8',newline='\n').write(s)
