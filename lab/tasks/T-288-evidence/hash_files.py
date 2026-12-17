import hashlib
from pathlib import Path
ev=Path(r"C:\111\herness\lab\tasks\T-288-evidence")
paths=[ev/"REPORT.md",ev/"summary.json",ev/"manifest.json",ev/"sources-snapshot.json",ev/"questions-dev.json",ev/"plan.json",ev/"run-verification.txt",ev/"preconditions.txt",ev/"preconditions-file-checks.txt",ev/"postconditions.txt",ev/"run-start.txt",ev/"e2e-console-rc.txt",ev/"raw-dev/20261217-175353/result.json",ev/"raw-dev/20261217-175353/telemetry.jsonl",ev/"raw-dev/20261217-175353/stream.jsonl",ev/"raw-dev/20261217-175353/user-message.json"]
for p in paths:
 if p.exists(): print(hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_size,p.relative_to(ev).as_posix())
