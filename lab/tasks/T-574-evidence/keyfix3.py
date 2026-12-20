from pathlib import Path
p=Path(r'C:\111\herness\tests\test_agent_view_identity.py')
s=p.read_text(encoding='utf-8')
old="aid='aidOther'"
new="aid='aidB'"
assert s.count(old)==2
p.write_text(s.replace(old,new),encoding='utf-8')
print('replacement keeps differing name, gets common aid so becomes unmatched only on name, not aid')
