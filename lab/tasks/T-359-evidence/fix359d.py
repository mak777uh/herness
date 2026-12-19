p=r'C:\111\herness\lab\tasks\T-359-evidence\test_t359_agent_impact.py'
s=open(p,encoding='utf-8').read()
s=s.replace('agent_evidence=["schema+tests+negative"], **base)','agent_evidence=["schema+tests+negative"], ui_impact="no", ui_note="n", **base)')
open(p,'w',encoding='utf-8',newline='\n').write(s)
