import hashlib,json,time
from pathlib import Path
active=Path(r"C:\Users\Admin\herness-ui\herness-ui.exe")
out={"captured_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"active_ui":{"path":str(active),"size":active.stat().st_size,"sha256":hashlib.sha256(active.read_bytes()).hexdigest()},"active_gui_pid":28424}
(Path(r"C:\111\herness\lab\tasks\T-168-evidence")/"active-check.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(out)
for f in ["ci-run-49898519721.json","active-check.json"]:
 p=Path(r"C:\111\herness\lab\tasks\T-168-evidence")/f; print(f,hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_size)
