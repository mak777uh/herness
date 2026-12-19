"""T-431 smoke on a temp copy of the real board (real board untouched)."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PY = sys.executable
tmp = Path(tempfile.mkdtemp(prefix="t431-smoke-"))
try:
    board = tmp / "board.json"
    shutil.copyfile(ROOT / "lab/tasks/board.json", board)
    before = board.read_bytes()
    cmd = [PY, str(ROOT / "bin/subagent_pulse.py"), "--all", "--board", str(board),
           "--executors", str(ROOT / "lab/tasks/executors.json"),
           "--assignments", str(tmp / "executor-assignments.jsonl"), "--json"]
    out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT), timeout=120)
    print("rc", out.returncode, out.stderr[:400])
    data = json.loads(out.stdout)
    print("assigned", data["assigned"])
    for item in data["executors"]:
        print(item["executor"], item.get("assigned"), item.get("task_id"), item.get("assignment_id"), item.get("reason"))
        assert item.get("prompt") and "task_protocol.py finish" in item["prompt"]
    again = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT), timeout=120)
    data2 = json.loads(again.stdout)
    print("second pulse assigned", data2["assigned"], [i.get("reason") for i in data2["executors"]])
    assert data2["assigned"] == 0
    b2 = json.loads(board.read_text(encoding="utf-8"))
    owners = {t["id"]: t.get("owner") for t in b2["tasks"] if t.get("status") == "claimed"}
    print("claimed owners in temp board:", {k: v for k, v in owners.items() if v and v.startswith("executor-")})
    lines = (tmp / "executor-assignments.jsonl").read_text(encoding="utf-8").splitlines()
    print("assignment lines", len(lines))
    assert board.read_bytes() != before
    print("SMOKE OK (temp copy only; real board untouched)")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
