import hashlib,json,time,subprocess
from pathlib import Path
ev=Path(r"C:\111\herness\lab\tasks\T-176-evidence"); out=Path(r"C:\111\herness-lab\results\E2E-PERIODIC\T-176-20261217"); active=Path(r"C:\Users\Admin\herness-ui\herness-ui.exe"); exe=Path(r"C:\Users\Admin\herness-ui-t176-temp\herness-ui-t176.exe")
def h(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
shots={p.name:{"path":str(p),"size":p.stat().st_size,"sha256":h(p)} for p in sorted(out.glob("*.png"))}
(ev/"screenshot-hashes.json").write_text(json.dumps(shots,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
ctx={"captured_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"ui_base_head":"6d1b6a1","ui_after":"d9d486e","temp_exe":{"path":str(exe),"size":exe.stat().st_size,"sha256":h(exe)},"active_ui":{"path":str(active),"size":active.stat().st_size,"sha256":h(active)},"active_gui_pid":28424,"screenshots":shots}
(ev/"build-context.json").write_text(json.dumps(ctx,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
tc={}
for n,c in [("cargo",["cargo","--version"]),("rustc",["rustc","--version"])]:
 try: tc[n]=subprocess.check_output(c,stderr=subprocess.STDOUT).decode().strip()
 except Exception as e: tc[n]=f"error {e}"
tc["ui_head"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=r"C:\111\herness-ui-rs").decode().strip(); tc["ci_run"]="49912506681"
(ev/"toolchain-context.json").write_text(json.dumps(tc,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps(ctx,ensure_ascii=False,indent=2)); print(tc)
for p in sorted(ev.iterdir()):
 if p.is_file(): print("EVID",p.name,h(p),p.stat().st_size)
for key,p in [("ui_a11y",r"C:\111\herness-ui-rs\src\a11y.rs"),("ui_app",r"C:\111\herness-ui-rs\src\app.rs"),("docs",r"C:\111\herness\docs\UI-T176-MODAL-FOCUS.md")]: print("SRC",key,h(p),Path(p).stat().st_size)
