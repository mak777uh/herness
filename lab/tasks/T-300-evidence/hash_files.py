import hashlib, json
from pathlib import Path
root=Path(r"C:\111\herness"); ev=root/"lab/tasks/T-300-evidence"; rep=root/"lab/reports"
paths=[root/"herness-ui/src/app.rs",rep/"UI-VISUAL-20261217T1838Z.json",rep/"UI-VISUAL-20261217T1838Z-summary.md",rep/"UI-VISUAL-20261217T1838Z/index.json",rep/"UI-VISUAL-20261217T1838Z/README.md",rep/"UI-VISUAL-20261217T1739Z.json",rep/"UI-VISUAL-20261217T1739Z-summary.md",ev/"capture-manifest.json",ev/"t300-tests.txt",ev/"all-ui-tests.txt",ev/"pointer-check.txt",ev/"REPORT.md"]
for p in paths: print(hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_size,p.relative_to(root).as_posix())
for p in sorted((rep/"UI-VISUAL-20261217T1838Z/screens").glob("*.png")): print(hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_size,p.relative_to(root).as_posix())
