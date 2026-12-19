"""Точечная корректировка T-428 evidence: логи содержат случайные temp-имена, поэтому их sha256
не воспроизводим. Оставляем у логов только kind=report (без sha256), как делает make_result.py;
пересобирает result JSON и атомарно обновляет ТОЛЬКО запись T-428 в board.json (статус/вердикт
не меняются)."""
import json, os, shutil, sys
from pathlib import Path
ROOT = Path(r"C:\111\herness")
import subprocess
subprocess.run([sys.executable, str(ROOT / "lab/tasks/T-428-evidence/make_result.py")], check=True)
res = json.loads((ROOT / "lab/tasks/T-428-result.json").read_text(encoding="utf-8"))
board = ROOT / "lab/tasks/board.json"
data = json.loads(board.read_text(encoding="utf-8"))
t = [x for x in data["tasks"] if x["id"] == "T-428"][0]
assert t["status"] == "done" and t["verdict"] == "PASS"
before = json.dumps({k: v for k, v in t.items() if k != "evidence"}, sort_keys=True)
t["evidence"] = res["evidence"]
after = json.dumps({k: v for k, v in t.items() if k != "evidence"}, sort_keys=True)
assert before == after
tmp = board.with_suffix(".json.t428tmp")
tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
os.replace(tmp, board)
print("board evidence updated; kinds:", [(e["kind"], e["ref"].split("/")[-1]) for e in res["evidence"]])
