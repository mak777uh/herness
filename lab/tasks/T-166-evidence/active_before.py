import hashlib, json, os, time
from pathlib import Path
active=Path(r"C:\Users\Admin\herness-ui")
out={"captured_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"active":{"ui":{},"cli":{}}}
for key,name in [("ui","herness-ui.exe"),("cli","herness-cli.exe")]:
    p=active/name
    if p.exists(): out["active"][key]={"name":name,"path":str(p),"size":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"mtime":p.stat().st_mtime}
print(json.dumps(out,ensure_ascii=False,indent=2))
Path(r"C:\111\herness\lab\tasks\T-166-evidence\active-before.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
