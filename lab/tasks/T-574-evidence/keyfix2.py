from pathlib import Path
p=Path(r'C:\111\herness\tests\test_agent_view_identity.py')
s=p.read_text(encoding='utf-8')
old="mp2,h2=associate([old],[{'key':0,'sig':replacement['sig']}],1,threshold=.55)"
new="mp2,h2=associate([old],[{'key':0,'sig':replacement['sig']}],1,threshold=.75)"
assert s.count(old)==1
p.write_text(s.replace(old,new),encoding='utf-8')
print('own test fixture threshold fixed to eligible value .75')
