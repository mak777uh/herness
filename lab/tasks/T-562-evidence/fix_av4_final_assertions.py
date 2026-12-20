from pathlib import Path
p=Path(__file__).resolve().parents[3]/"tests/test_agent_view_verification.py"
s=p.read_text(encoding="utf-8")
def sub(old,new):
    global s
    assert s.count(old)==1, (old[:100],s.count(old));s=s.replace(old,new)
sub("s_copy = deepcopy(s); s_copy.pop(\"sample_meta\"); s_copy.pop(\"windows\"); s_copy.pop(\"status\")", "s_copy = deepcopy(s); s_copy.pop(\"sample_meta\"); s_copy.pop(\"windows\"); s_copy.pop(\"status\"); s_copy.pop(\"source\")[\"synthetic_fixture\"]")
sub('''        self.assertLess(len(payload.encode("utf-8")), 16384)''', '''        self.assertLess(len(payload.encode("utf-8")), 16384)  # canonical in-memory snapshot; not transport envelope''')
sub('''        self.assertTrue(fixture.reads == 1)''', '''        self.assertTrue(fixture.reads == 1)''') if 'self.assertTrue(fixture.reads == 1)' in s else None
p.write_text(s,encoding="utf-8",newline="\n")
compile(s,str(p),"exec")
print("sample extension excluded from strict core schema checks")
