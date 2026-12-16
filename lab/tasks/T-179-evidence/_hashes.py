import hashlib
from pathlib import Path
ev=Path(r"C:\111\herness\lab\tasks\T-179-evidence")
for p in sorted(ev.iterdir()):
 if p.is_file(): print(p.name,hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_size)
print("docs",hashlib.sha256(Path(r"C:\111\herness\docs\UI-T179-POST-DEPLOY-SMOKE.md").read_bytes()).hexdigest())
