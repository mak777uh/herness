import hashlib
from pathlib import Path
ev=Path(r"C:\111\herness\lab\tasks\T-184-evidence")
for p in sorted(ev.iterdir()):
 if p.is_file(): print(p.name,hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_size)
for p in [r"C:\111\herness\docs\UI-T184-ACTIVE-VISUAL.md",r"C:\111\herness-lab\results\E2E-PERIODIC\T-184-20261217\active-window.png"]:
 print(p,hashlib.sha256(Path(p).read_bytes()).hexdigest())
