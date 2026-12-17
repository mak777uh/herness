from pathlib import Path
import re
p=Path(r'C:\111\herness\core-rs\src\loopmod.rs')
s=p.read_text(encoding='utf-8')
lines=s.splitlines()
terms=['fetch','webfetch','browser','search','"read"','"list"','"write"','"head"','"shell"','policy','registry','tool_allowed','Tool::','allowed_tools','fn run_tool','fn execute','S13','tools:','Tools']
for term in terms:
    print('=== TERM',term)
    n=0
    for i,l in enumerate(lines,1):
        if term.lower() in l.lower():
            print(f'{i}: {l[:240]}')
            n+=1
            if n>=20: break
