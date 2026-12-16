import json,hashlib,time
from pathlib import Path
hist=Path(r"C:\111\herness\intake\history.jsonl"); state=Path(r"C:\Users\Admin\AppData\Local\herness-ui\data\state.json"); ev=Path(r"C:\111\herness\lab\tasks\T-179-evidence")
out=json.loads((ev/"active-after.json").read_text(encoding="utf-8"))
out.update({"active_history_sha256":hashlib.sha256(hist.read_bytes()).hexdigest(),"active_history_mtime":hist.stat().st_mtime,"active_state_sha256":hashlib.sha256(state.read_bytes()).hexdigest(),"active_state_mtime":state.stat().st_mtime,"active_history_mtime_unchanged":abs(hist.stat().st_mtime-1797458262.1635287)<0.01,"active_state_mtime_unchanged":abs(state.stat().st_mtime-1797439050.8901198)<0.01})
(ev/"active-after.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); print(out)
