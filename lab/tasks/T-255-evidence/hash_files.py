import hashlib
from pathlib import Path
ev=Path(r"C:\111\herness\lab\tasks\T-255-evidence")
for p in sorted(ev.iterdir()):
 if p.is_file(): print(p.name,hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_size)
for p in [r"C:\111\herness\bin\user_message.py",r"C:\111\herness\bin\room_ui.py",r"C:\111\herness\lab\rubric_missing_file.py",r"C:\111\herness\tests\t255_missing_path_message_cases.py",r"C:\111\herness\tests\t188_missing_file_rubric_cases.py",r"C:\111\herness-lab\e2e-headless.ps1",r"C:\111\herness-lab\ISSUES.md"]:
 q=Path(p); print(p,hashlib.sha256(q.read_bytes()).hexdigest(),q.stat().st_size)
