import hashlib,json,subprocess,time
from pathlib import Path
ev=Path(r"C:\111\herness\lab\tasks\T-177-evidence"); out=Path(r"C:\111\herness-lab\results\E2E-PERIODIC\T-177-20261217")
def h(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
shots={p.name:{"path":str(p),"size":p.stat().st_size,"sha256":h(p)} for p in sorted(out.glob("*.png"))}
(ev/"screenshot-hashes.json").write_text(json.dumps(shots,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
tc={}
for n,c in [("cargo",["cargo","--version"]),("rustc",["rustc","--version"])]:
 try: tc[n]=subprocess.check_output(c,stderr=subprocess.STDOUT).decode().strip()
 except Exception as e: tc[n]=f"error {e}"
tc["ui_head"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=r"C:\111\herness-ui-rs").decode().strip(); tc["ci_run"]="49912506681"
(ev/"toolchain-context.json").write_text(json.dumps(tc,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps(shots,ensure_ascii=False,indent=2)); print(tc)
for p in sorted(ev.iterdir()):
 if p.is_file(): print("EVID",p.name,h(p),p.stat().st_size)
