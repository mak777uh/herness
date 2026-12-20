"""T-560: run tests.test_agent_view in a child interpreter and write a fresh log.

Usage: python -B lab/tasks/T-560-evidence/run_tests_560.py <log-name>
Prints the child's rc and the summary lines.  Exit code = child rc.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
name = sys.argv[1] if len(sys.argv) > 1 else "final-tests.log"
proc = subprocess.run(
    [sys.executable, "-B", "-m", "unittest", "tests.test_agent_view", "-v"],
    cwd=r"C:\111\herness", capture_output=True, text=True, encoding="utf-8", errors="replace",
)
out = proc.stdout + proc.stderr
(HERE / name).write_text(out, encoding="utf-8", newline="\n")
lines = [ln for ln in out.splitlines() if ln.strip()]
print("rc:", proc.returncode, "| log:", name)
for ln in lines[-4:]:
    print(" ", ln)
bad = [ln for ln in lines if " ... FAIL" in ln or " ... ERROR" in ln]
for ln in bad[:12]:
    print("  BAD:", ln[:160])
sys.exit(proc.returncode)
