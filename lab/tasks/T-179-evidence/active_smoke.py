import json,re,hashlib,time
from pathlib import Path
from datetime import datetime
root=Path(r"C:\111\herness"); logp=Path(r"C:\Users\Admin\AppData\Local\herness-ui\logs\client.log"); hist=root/"intake"/"history.jsonl"; statep=Path(r"C:\Users\Admin\AppData\Local\herness-ui\data\state.json")
log=logp.read_text(encoding="utf-8",errors="replace")
marker="2026-12-17 00:56:24"
idx=log.rfind(marker)
post=log[idx:] if idx>=0 else ""
lines=hist.read_text(encoding="utf-8").splitlines()
rows=[]
for l in lines:
    try: rows.append(json.loads(l))
    except Exception: pass
postrows=[r for r in rows if str(r.get("at","")) >= "2026-12-17T00:56:24"]
state={}
try:
    s=json.loads(statep.read_text(encoding="utf-8")); state={"keys":list(s.keys()),"sessions":len(s.get("sessions",[])) if isinstance(s.get("sessions"),list) else s.get("sessions"),"cells":len(s.get("cells",[])) if isinstance(s.get("cells"),list) else s.get("cells")}
except Exception as e: state={"error":str(e)}
def summary(r):
    return {k:r.get(k) for k in ("id","task","verdict","kind","pending","seconds","at","asked_at") if k in r}
def h(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
out={"captured_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"active_gui_pid":8048,"client_log":{"path":str(logp),"size":logp.stat().st_size,"mtime":logp.stat().st_mtime,"sha256":h(logp),"post_deploy_marker_found":idx>=0,"post_deploy_lines":len(post.splitlines()),"post_deploy_panic_lines":[l for l in post.splitlines() if re.search(r'panic|panicked|thread .*panicked',l,re.I)],"post_deploy_head":post.splitlines()[:6],"post_deploy_tail":post.splitlines()[-8:],"whole_log_panic_lines":[l for l in log.splitlines() if re.search(r'panicked|thread .*panicked',l,re.I)][:10]},"history":{"path":str(hist),"size":hist.stat().st_size,"mtime":hist.stat().st_mtime,"sha256":h(hist),"lines":len(rows),"last5":[summary(r) for r in rows[-5:]],"post_deploy_count":len(postrows),"post_deploy":[summary(r) for r in postrows[-5:]]},"state":{"path":str(statep),"keys":state.get("keys"),"sessions":state.get("sessions"),"cells":state.get("cells"),"mtime":statep.stat().st_mtime if statep.exists() else None}}
Path(r"C:\111\herness\lab\tasks\T-179-evidence\active-smoke.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps(out,ensure_ascii=False,indent=2)[:8000])
