from pathlib import Path
import sys
root=Path(__file__).resolve().parents[3]
p=root/"tests/test_agent_view_verification.py"
s=p.read_text(encoding="utf-8")
def sub(a,b):
    global s
    assert s.count(a)==1, (a[:110],s.count(a))
    s=s.replace(a,b)
sub('any(part in role for part in ("password", "secret"))', 'any(part in role.replace("_", "").replace("-", "") for part in ("password", "secret"))')
# Keep each reference path stable to sibling removal: semantic path includes model-supplied logical key.
sub('''        for i, top in enumerate(raw):
            visit(top, (i,))''', '''        for top in raw:
            visit(top, ())''')
sub('''            for i, child in enumerate(entry.get("children", [])):
                visit(child, (*chain, i), hidden, password)''', '''            for child in entry.get("children", []):
                visit(child, (*chain, self.node_digest((self.uid, chain, self.node_key(child)))), hidden, password)''')
p.write_text(s,encoding='utf-8',newline='\n')
compile(s,str(p),'exec')
print("role normalization and test-oracle path identity updated")
