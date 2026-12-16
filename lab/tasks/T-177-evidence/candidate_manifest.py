import hashlib,json,time,subprocess
from pathlib import Path
cand=Path(r"C:\Users\Admin\herness-ui-t177-candidate"); ev=Path(r"C:\111\herness\lab\tasks\T-177-evidence"); active=Path(r"C:\Users\Admin\herness-ui")
def h(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
out={"captured_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"source_head":subprocess.check_output(["git","rev-parse","HEAD"],cwd=r"C:\111\herness-ui-rs").decode().strip(),"candidate":{},"active_after":{},"commands":{"lib":"cargo test --release --lib","bin":"cargo test --release --bin herness-ui","check":"cargo check --bin herness-ui","build":"cargo build --release --bins"}}
for key,name in [("ui","herness-ui.exe"),("cli","herness-cli.exe")]:
 for label,base in [("candidate",cand),("active_after",active)]:
  p=base/name; out[label][key]={"name":name,"path":str(p),"size":p.stat().st_size,"sha256":h(p),"mtime":p.stat().st_mtime}
print(json.dumps(out,ensure_ascii=False,indent=2)); (ev/"candidate-manifest.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); (cand/"candidate-manifest.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
