"""Correct own test's name mismatch and run scoped identity + core drafts."""
from pathlib import Path
import subprocess, sys
r=Path(r'C:\111\herness')
p=r/'tests/test_agent_view_identity.py'
s=p.read_text(encoding='utf-8')
old="        replacement={'sig':dict(new2['sig'],aid='aidOther')}"
new="        replacement={'sig':dict(new2['sig'],nm='DIFFERENT',rect=[0,0,11,10])}"
assert s.count(old)==1
p.write_text(s.replace(old,new),encoding='utf-8')
cmd=[sys.executable,'-B','-m','unittest','tests.test_agent_view_identity','tests.test_agent_view_core','tests.test_agent_view_v2_draft']
with (r/'lab/tasks/T-574-evidence/unittest-t574.log').open('w',encoding='utf-8') as f: rc=subprocess.call(cmd,stdout=f,stderr=subprocess.STDOUT,cwd=r)
print('rc',rc)
print((r/'lab/tasks/T-574-evidence/unittest-t574.log').read_text(encoding='utf-8')[-1700:])
raise SystemExit(rc)
