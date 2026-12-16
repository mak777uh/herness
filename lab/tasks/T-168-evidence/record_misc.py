import hashlib,json,time
from pathlib import Path
ev=Path(r"C:\111\herness\lab\tasks\T-168-evidence"); out=Path(r"C:\111\herness-lab\results\E2E-PERIODIC\T-168-20261216")
files={}
for p in sorted(out.glob("*.png")):
    files[p.name]={"path":str(p),"size":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
(ev/"screenshot-hashes.json").write_text(json.dumps(files,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps(files,ensure_ascii=False,indent=2))
exe=Path(r"C:\Users\Admin\herness-ui-t168-temp\herness-ui-t168.exe")
print("temp_exe",exe.stat().st_size,hashlib.sha256(exe.read_bytes()).hexdigest())
ctx={"captured_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"ui_base_head":"928b0113df44f54be143db593204f10c3a382253","temp_exe":{"path":str(exe),"size":exe.stat().st_size,"sha256":hashlib.sha256(exe.read_bytes()).hexdigest()},"screenshots":files}
(ev/"build-context.json").write_text(json.dumps(ctx,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
