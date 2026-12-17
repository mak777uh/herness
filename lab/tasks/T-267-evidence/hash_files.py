import hashlib
from pathlib import Path
ev=Path(r"C:\111\herness\lab\tasks\T-267-evidence")
for p in sorted(ev.iterdir()):
 if p.is_file(): print(p.name,hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_size)
for p in [r"C:\111\herness\bin\accept_finish.py",r"C:\111\herness\core-rs\accept-run.ps1",r"C:\111\herness\tests\t267_finalization_cases.py",r"C:\111\herness-lab\ISSUES.md"]:
 q=Path(p); print(p,hashlib.sha256(q.read_bytes()).hexdigest(),q.stat().st_size)
