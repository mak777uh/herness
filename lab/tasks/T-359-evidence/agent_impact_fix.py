p=r'C:\111\herness\core\task_protocol.py'
s=open(p,encoding='utf-8').read()
old=s[s.index('        if self.agent_impact == "unknown" and self.status in ('):s.index('        if (self.status in ("done", "submitted", "verified", "accepted")\n                and self.agent_impact == "yes"')]
new='''        # T-359: fail-closed unknown is enforced at domain advance gates (claim/assign/finish/submit),
        # not in generic validate() (keeps historical board/archive loadable without rewriting records).
'''
s=s.replace(old,new)
open(p,'w',encoding='utf-8',newline='\n').write(s)
