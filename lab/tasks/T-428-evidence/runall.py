"""Запускает все проверки T-428 и сохраняет логи (через subprocess, без внешней оболочки)."""
import subprocess, sys
from pathlib import Path
ROOT = Path(r"C:\111\herness")
EV = ROOT / "lab" / "tasks" / "T-428-evidence"
runs = [
    ("test-t428.log", [sys.executable, "tests/test_t428_ww.py"]),
    ("junction-dir.log", [sys.executable, "lab/tasks/T-428-evidence/probe_junction.py"]),
    ("junction-file.log", [sys.executable, "lab/tasks/T-428-evidence/probe_junction_file.py"]),
    ("misc-negative.log", [sys.executable, "lab/tasks/T-428-evidence/probe_junction_file2.py"]),
    ("atomic-proof.log", [sys.executable, "lab/tasks/T-428-evidence/probe_atomic.py"]),
]
bad = 0
for log, cmd in runs:
    r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8")
    (EV / log).write_text(r.stdout + r.stderr, encoding="utf-8")
    oks = sum(1 for line in r.stdout.splitlines() if line.startswith("[ok]"))
    print(f"{log}: rc={r.returncode} ok={oks} :: {r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''}")
    bad += (r.returncode != 0)
print("ALL_GREEN" if bad == 0 else f"FAILURES {bad}")
sys.exit(0 if bad == 0 else 1)
