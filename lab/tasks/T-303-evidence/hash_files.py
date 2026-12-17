import hashlib, json
from pathlib import Path
root=Path(r"C:\111\herness"); ev=root/"lab/tasks/T-303-evidence"; rep=root/"lab/reports"
paths=[rep/"AUDIT-3-ARCHITECTURE-20261217.md",rep/"AUDIT-3-ARCHITECTURE-20261217.json",ev/"AUDIT-3-ARCHITECTURE-20261217.md",ev/"AUDIT-3-ARCHITECTURE-20261217.json",ev/"build_audit3.py",ev/"build-output.txt"]
for p in paths: print(hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_size,p.relative_to(root).as_posix())
print("inputs:")
for p in sorted(Path(r"C:\111\herness-lab\reports").glob("*")):
 if p.name in ("CELL-TOOLS-R1-PROPOSAL.md","CELL-TOOLS-R1-INGEST-PROPOSAL.md","CELL-TOOLS-R1-TOOLING-FIRST-PRINCIPLES.md","AUDIT-CANDIDATE-FIRST-PRINCIPLES-20261217.md","AUDIT-CANDIDATE-WHAT-IS-INVISIBLE-20261217.md","AUDIT-CANDIDATE-HERNESS-FROM-FIRST-PRINCIPLES-R1-20261217.md","AUDIT-CANDIDATE-FIRST-PRINCIPLES-20261218.md","PROPOSAL-SELF-MAINTAINING-ORGANIZATION-20261217.md","PROPOSAL-ORG-KERNEL-20261217.md"):
  print(hashlib.sha256(p.read_bytes()).hexdigest(),p.name)
