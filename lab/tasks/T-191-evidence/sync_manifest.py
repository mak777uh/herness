import hashlib,json,time,subprocess
from pathlib import Path
lab=Path(r"C:\111\herness-lab"); ev=Path(r"C:\111\herness\lab\tasks\T-191-evidence")
def h(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
files=["UI-REVIEW.md","STATE.md","ISSUES.md","UI-TYPOGRAPHY-R1.md","UI-ZONING.md"]
out={"captured_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"files":{},"ui_head":subprocess.check_output(["git","rev-parse","HEAD"],cwd=r"C:\111\herness-ui-rs").decode().strip(),"active_gui_pid":31092,"active_exe_sha256":h(r"C:\Users\Admin\herness-ui\herness-ui.exe"),"active_screenshot":{"path":r"C:\111\herness-lab\results\E2E-PERIODIC\T-184-20261217\active-window.png","sha256":h(r"C:\111\herness-lab\results\E2E-PERIODIC\T-184-20261217\active-window.png")},"active_history_sha256":h(r"C:\111\herness\intake\history.jsonl"),"active_state_sha256":h(r"C:\Users\Admin\AppData\Local\herness-ui\data\state.json")}
for f in files:
 p=lab/f; out["files"][f]={"path":str(p),"size":p.stat().st_size,"sha256":h(p),"mtime":p.stat().st_mtime}
(ev/"docs-sync-manifest.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); print(json.dumps(out,ensure_ascii=False,indent=2))
# validation checks
checks={}
ui=(lab/"UI-REVIEW.md").read_text(encoding="utf-8"); st=(lab/"STATE.md").read_text(encoding="utf-8"); iss=(lab/"ISSUES.md").read_text(encoding="utf-8")
for key,ok in {
 "UI-REVIEW T-191": "## T-191 — UI docs sync after T-184" in ui,
 "UI-REVIEW d9d486e": "d9d486e" in ui,
 "UI-REVIEW active screenshot": "active-window.png" in ui and "1afeac37" in ui,
 "UI-REVIEW 100% scale": "100% scale" in ui and "100%" in ui,
 "UI-REVIEW P2/P3": "P2/P3 limits" in ui and "P3 historical data" in ui,
 "UI-REVIEW no full WCAG/screen-reader": "полного WCAG" in ui and "screen-reader" in ui,
 "STATE UI snapshot": "UI SNAPSHOT — T-191" in st,
 "STATE active screenshot/PID": "active-window.png" in st and "31092" in st and "1afeac37" in st,
 "STATE P2/P3": "P2/P3 limits" in st and "P3 historical data" in st,
 "ISSUES T-191 section": "## T-191 — UI docs sync after T-184" in iss,
 "ISSUES BUG-008 stale fixed": "| BUG-008 |" in iss and "FIXED-VERIFY" in iss.split("| BUG-008 |",1)[1].split("\n",1)[0],
 "ISSUES OPT-002 stale fixed": "| OPT-002 |" in iss and "FIXED-VERIFY" in iss.split("| OPT-002 |",1)[1].split("\n",1)[0],
 "ISSUES BUG-009/OPT-010 remain in progress": "| BUG-009 |" in iss and "| OPT-010 |" in iss,
 "UI-TYPOGRAPHY T-191 note": "T-191 sync" in (lab/"UI-TYPOGRAPHY-R1.md").read_text(encoding="utf-8"),
 "UI-ZONING T-191 note": "T-191 sync" in (lab/"UI-ZONING.md").read_text(encoding="utf-8"),
}.items(): checks[key]=ok
print("CHECKS",json.dumps(checks,ensure_ascii=False,indent=2)); (ev/"doc-sync-checks.json").write_text(json.dumps(checks,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
