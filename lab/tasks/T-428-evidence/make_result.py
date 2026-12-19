"""Собирает lab/tasks/T-428-result.json с реальными sha256 (снимок на момент finish)."""
import hashlib, json
from pathlib import Path
ROOT = Path(r"C:\111\herness")
def sha(p): return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
files = [
    "core/workspace_write.py", "bin/workspace_write.py", "tests/test_t428_ww.py",
    "tests/test-manifest.json", "lab/reports/T-428-FILE-WRITE-R0.md",
    "lab/tasks/T-428-evidence/test-t428.log", "lab/tasks/T-428-evidence/junction-dir.log",
    "lab/tasks/T-428-evidence/junction-file.log", "lab/tasks/T-428-evidence/misc-negative.log",
    "lab/tasks/T-428-evidence/atomic-proof.log",
]
res = json.loads((ROOT / "lab/tasks/T-428-result.json").read_text(encoding="utf-8"))
log_files = {"lab/tasks/T-428-evidence/test-t428.log", "lab/tasks/T-428-evidence/junction-dir.log", "lab/tasks/T-428-evidence/junction-file.log", "lab/tasks/T-428-evidence/misc-negative.log", "lab/tasks/T-428-evidence/atomic-proof.log"}
res["evidence"] = [{"kind": "file", "ref": f, "sha256": sha(f)} if f not in log_files else {"kind": "report", "ref": f} for f in files]
res["evidence"].append({"kind": "test", "ref": "py -3.13 tests/test_t428_ww.py", "rc": 0})
(ROOT / "lab/tasks/T-428-result.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("evidence:", len(res["evidence"]))
