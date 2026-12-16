import hashlib,json,time
from pathlib import Path
root=Path(r"C:\111\herness"); home=Path(r"C:\Users\Admin\AppData\Local\herness-ui"); ev=Path(r"C:\111\herness\lab\tasks\T-184-evidence"); pre=json.loads((ev/"pre-restart.json").read_text(encoding="utf-8"))
def h(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
hist=root/"intake"/"history.jsonl"; state=home/"data"/"state.json"
intake={}
for p in sorted((root/"intake").rglob("*")):
 if p.is_file(): intake[str(p.relative_to(root))]={"size":p.stat().st_size,"sha256":h(p)}
out={"captured_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"active_ui_pid":31092,"active_ui_title":"herness — комната","active_ui_window_handle":482805924,"active_ui_exe_sha256":h(r"C:\Users\Admin\herness-ui\herness-ui.exe"),"history":{"path":str(hist),"sha256":h(hist),"size":hist.stat().st_size,"mtime":hist.stat().st_mtime,"lines":len(hist.read_text(encoding="utf-8").splitlines()),"same_as_pre":h(hist)==pre["history"]["sha256"]},"state":{"path":str(state),"sha256":h(state),"size":state.stat().st_size,"mtime":state.stat().st_mtime,"same_as_pre":h(state)==pre["state"]["sha256"]},"intake":{"count":len(intake),"same_as_pre":intake==pre["intake"]},"log":{"path":str(home/"logs"/"client.log"),"sha256":h(home/"logs"/"client.log"),"size":(home/"logs"/"client.log").stat().st_size}}
(ev/"post-restart.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); print(json.dumps(out,ensure_ascii=False,indent=2))
