from pathlib import Path
p = Path(r"C:\111\herness\triad\variants.py")
s = p.read_text(encoding="utf-8")
s = s.replace('errors="replace", newline="", cwd=cwd)', 'errors="replace", cwd=cwd)')
p.write_text(s, encoding="utf-8")
print("newline kwarg removed:", 'newline=""' not in s)
print(s[s.index("_CHILD_MAIN = "): s.index("_CHILD_MAIN = ") + 340])
