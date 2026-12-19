p=r'C:\111\herness\lab\tasks\T-359-evidence\test_t359_agent_impact.py'
s=open(p,encoding='utf-8').read()
s=s.replace('        bad_close = t(agent_impact="yes", agent_note="CLI exit codes contract", status="done", verdict="PASS", evidence=[])','        base = dict(owner="o", claimed_at="2026-12-19T10:00:00Z", finished_at="2026-12-19T11:00:00Z", limitations="l", reason="r")\n        bad_close = t(agent_impact="yes", agent_note="CLI exit codes contract", status="done", verdict="PASS", evidence=[], **base)')
s=s.replace('        ok_close = t(agent_impact="yes", agent_note="CLI exit codes contract", status="done", verdict="PASS", agent_evidence=["schema+tests+negative"], evidence=[]); ok_close.validate()','        ok_close = t(agent_impact="yes", agent_note="CLI exit codes contract", status="done", verdict="PASS", agent_evidence=["schema+tests+negative"], evidence=[], **base); ok_close.validate()')
open(p,'w',encoding='utf-8',newline='\n').write(s)
