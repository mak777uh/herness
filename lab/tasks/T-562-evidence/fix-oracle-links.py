from pathlib import Path
p = Path(r"C:\111\herness\tests\test_agent_view_verification.py")
s = p.read_text(encoding="utf-8")
replacements = {
    "item = self.node(entry, self.node_digest(chain), self.node_digest(chain[:-1]))": "item = self.node(entry, self.node_digest(chain), self.node_digest(chain[:-1]) if len(chain) > 1 else None)",
    'self.assertEqual(self.by_name["Name"], next(n["id"] for n in snap["scene"]["nodes"] if n["name"] == "Name"))': 'self.assertEqual({n["id"] for n in snap["scene"]["nodes"] if n["name"] in {"Name", "Window"}}, {self.by_name["Name"], next(n["id"] for n in self.prev["scene"]["nodes"] if n["name"] == "Synthetic document")})',
}
for old,new in replacements.items():
    assert old in s, old
    s=s.replace(old,new)
compile(s,str(p),"exec")
p.write_text(s,encoding="utf-8",newline="\n")
print("explicit root parent fixed and visible-ID expectation aligned to path-key fixture")
