import hashlib,json,time
from pathlib import Path
ev=Path(r"C:\111\herness\lab\tasks\T-170-evidence"); out=Path(r"C:\111\herness-lab\results\E2E-PERIODIC\T-170-20261216"); active=Path(r"C:\Users\Admin\herness-ui\herness-ui.exe"); exe=Path(r"C:\Users\Admin\herness-ui-t170-temp\herness-ui-t170.exe")
def h(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
shots={p.name:{"path":str(p),"size":p.stat().st_size,"sha256":h(p)} for p in sorted(out.glob("*.png"))}
(ev/"screenshot-hashes.json").write_text(json.dumps(shots,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
ctx={"captured_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"ui_base_head":"7ceb3e2 (T-168)","ui_after":"6d1b6a1 (T-170)","temp_exe":{"path":str(exe),"size":exe.stat().st_size,"sha256":h(exe)},"active_ui":{"path":str(active),"size":active.stat().st_size,"sha256":h(active)},"active_gui_pid":28424,"screenshots":shots}
(ev/"build-context.json").write_text(json.dumps(ctx,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps(ctx,ensure_ascii=False,indent=2))
for name,p in [("ui_a11y",r"C:\111\herness-ui-rs\src\a11y.rs"),("ui_app",r"C:\111\herness-ui-rs\src\app.rs"),("docs_audit",r"C:\111\herness\docs\UI-T170-A11Y-AUDIT.md"),("lib",str(ev/"lib-tests.txt")),("bin",str(ev/"bin-tests.txt")),("check",str(ev/"cargo-check-bin.txt")),("hit_audit",str(ev/"hit-target-audit.txt")),("shots",str(ev/"screenshot-hashes.json")),("buildctx",str(ev/"build-context.json")),("ci",str(ev/"ci-run-49905228827.json"))]:
    print(name, h(p) if Path(p).exists() else "MISSING")
