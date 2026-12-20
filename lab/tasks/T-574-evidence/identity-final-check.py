"""Correct generated signature in own test and run documented suites."""
from pathlib import Path
import subprocess, sys
r=Path(r'C:\111\herness')
p=r/'tests/test_agent_view_identity.py'
s=p.read_text(encoding='utf-8')
assert s.count("aid='aidOther'")==1
p.write_text(s.replace("aid='aidOther'","aid='aidB'"),encoding='utf-8')
cmd=[sys.executable,'-B','-m','unittest','tests.test_agent_view_identity','tests.test_agent_view_core','tests.test_agent_view_v2_draft']
with (r/'lab/tasks/T-574-evidence/unittest-t574.log').open('w',encoding='utf-8') as f: rc=subprocess.call(cmd,stdout=f,stderr=subprocess.STDOUT,cwd=r)
print('rc',rc)
print((r/'lab/tasks/T-574-evidence/unittest-t574.log').read_text(encoding='utf-8')[-1700:])
raise SystemExit(rc)
