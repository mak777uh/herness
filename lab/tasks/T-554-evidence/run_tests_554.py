"""T-554: run the NEXUS lane test module in a child interpreter, wire output to a fresh log name."""
import subprocess
import sys

log = sys.argv[1] if len(sys.argv) > 1 else r"C:\111\herness\lab\tasks\T-554-evidence\final-tests.log"
proc = subprocess.run(
    [sys.executable, "-B", "-m", "unittest", "tests.test_nexus_lane", "-v"],
    cwd=r"C:\111\herness", capture_output=True, text=True, encoding="utf-8", errors="replace",
)
with open(log, "w", encoding="utf-8", newline="\n") as fh:
    fh.write(proc.stdout)
    fh.write(proc.stderr)
lines = (proc.stdout + proc.stderr).strip().splitlines()
print("rc:", proc.returncode)
for ln in lines[-8:]:
    print(ln)
sys.exit(proc.returncode)
