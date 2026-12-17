import hashlib
from pathlib import Path
root=Path(r"C:\111\herness"); ev=root/"lab/tasks/T-299-evidence"; rep=root/"lab/reports"
paths=[rep/"UI-VISUAL-20261217T1739Z.json",rep/"UI-VISUAL-20261217T1739Z-summary.md",rep/"UI-VISUAL-20261217T1739Z/index.json",rep/"UI-VISUAL-20261217T1739Z/README.md",ev/"capture-manifest.json",ev/"REPORT.md",ev/"click-details-test5.png",ev/"click-details-test5-client.log",ev/"pointer-check.txt"]
for p in paths: print(hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_size,p.relative_to(root).as_posix())
