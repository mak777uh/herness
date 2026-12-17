import hashlib
from pathlib import Path
ev=Path(r"C:\111\herness\lab\tasks\T-292-evidence")
paths=[ev/"REPORT.md",ev/"summary.json",ev/"manifest.json",ev/"sources-snapshot.json",ev/"questions-holdout.json",ev/"plan.json",ev/"run-verification.txt",ev/"preconditions.txt",ev/"preconditions-file-checks.txt",ev/"postconditions.txt",ev/"run-start.txt",ev/"e2e-console-rc.txt",ev/"pointer-check.txt",ev/"raw-holdout/20261217-184842/result.json",ev/"raw-holdout/20261217-184842/telemetry.jsonl",ev/"raw-holdout/20261217-184842/stream.jsonl",ev/"raw-holdout/20261217-184842/user-message.json"]
for p in paths:
 if p.exists(): print(hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_size,p.relative_to(ev).as_posix())
