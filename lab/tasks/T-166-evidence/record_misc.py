import hashlib,json,subprocess,time
from pathlib import Path
out=Path(r"C:\111\herness-lab\results\E2E-PERIODIC\T-166-20261216"); ev=Path(r"C:\111\herness\lab\tasks\T-166-evidence")
files={}
for p in sorted(out.glob("*.png")):
    files[p.name]={"path":str(p),"size":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
(ev/"screenshot-hashes.json").write_text(json.dumps(files,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps(files,ensure_ascii=False,indent=2))
env={}
for name,cmd in [("cargo",["cargo","--version"]),("rustc",["rustc","--version"])]:
    try: env[name]=subprocess.check_output(cmd,stderr=subprocess.STDOUT).decode().strip()
    except Exception as e: env[name]=f"error: {e}"
env["ui_head"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=r"C:\111\herness-ui-rs").decode().strip()
env["ci_run"]="49887578031"
(ev/"toolchain-context.json").write_text(json.dumps(env,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(env)
