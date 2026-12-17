import hashlib
from pathlib import Path
paths=[
 r"lab/reports/EXTERNAL-USE-1-HISTORY-BANK.md", r"lab/reports/EXTERNAL-USE-1-HISTORY-BANK.json",
 r"lab/tasks/T-287-evidence/build_bank.py", r"lab/tasks/T-287-evidence/verify_bank.py",
 r"lab/tasks/T-287-evidence/REPORT.md", r"lab/tasks/T-287-evidence/bank-validation.json",
 r"lab/tasks/T-287-evidence/bank-verification.txt", r"lab/tasks/T-287-evidence/history-snapshot.json",
 r"lab/tasks/T-287-evidence/build-output.txt", r"lab/tasks/T-287-evidence/syntax-check.txt",
 r"lab/tasks/T-287-evidence/history-hash-after.txt",
]
for p in paths:
 q=Path(p); print(hashlib.sha256(q.read_bytes()).hexdigest(), q.stat().st_size, p)
