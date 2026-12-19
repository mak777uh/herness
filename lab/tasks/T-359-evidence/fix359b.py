p=r'C:\111\herness\lab\tasks\T-359-evidence\test_t359_agent_impact.py'
s=open(p,encoding='utf-8').read()
s=s.replace('base = dict(owner="o", claimed_at="2026-12-19T10:00:00Z", finished_at="2026-12-19T11:00:00Z", limitations="l", reason="r")','base = dict(owner="o", claimed_at="2026-12-19T10:00:00Z", finished_at="2026-12-19T11:00:00Z", limitations="l", reason="r", evidence=[{"kind":"report","ref":"lab/reports/T-978.md","rc":0,"sha256":"a"*64}])')
s=s.replace('status="done", verdict="PASS", evidence=[], **base)','status="done", verdict="PASS", **base)')
s=s.replace('agent_evidence=["schema+tests+negative"], evidence=[], **base)','agent_evidence=["schema+tests+negative"], **base)')
open(p,'w',encoding='utf-8',newline='\n').write(s)
