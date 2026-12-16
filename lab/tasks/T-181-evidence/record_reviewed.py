import hashlib,json
from pathlib import Path
ev=Path(r"C:\111\herness\lab\tasks\T-181-evidence"); results=Path(r"C:\111\herness-lab\results\E2E-PERIODIC")
def h(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
items={
 "surrogate-active-history-copy.png":{"path":str(results/"T-181-20261217"/"surrogate-active-history-copy.png"),"kind":"in-app startup --screenshot of d9d486e candidate with temp copy of active state/history; NOT active window","note":"temp root lacks room/lab result data so survey shows warning and UNKNOWN rows; temp artifacts"},
 "ask-form-initial.png":{"path":str(results/"T-177-20261217"/"ask-form-initial.png"),"kind":"candidate d9d486e temp fixture (history ask-cards); NOT active window","note":"visual check of ask form labels/options/custom/skip/buttons"},
 "a11y-focus-trap-100.png":{"path":str(results/"T-177-20261217"/"a11y-focus-trap-100.png"),"kind":"candidate d9d486e temp overlay screenshot; NOT active window","note":"visual check of focus-trap overlay text/layout; focus trap behavior proven by T-176 synthetic test"},
 "plan-live-activity.png":{"path":str(results/"T-177-20261217"/"plan-live-activity.png"),"kind":"candidate d9d486e temp demo; NOT active window","note":"plan/activity typography regression reference"},
}
for k,v in items.items():
 p=Path(v["path"]); v["sha256"]=h(p); v["size"]=p.stat().st_size
(ev/"screenshots-reviewed.json").write_text(json.dumps(items,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); print(json.dumps(items,ensure_ascii=False,indent=2))
log=Path(r"C:\Users\Admin\AppData\Local\herness-ui\logs\client.log").read_text(encoding="utf-8").splitlines()
idx=[i for i,l in enumerate(log) if l.startswith("2026-12-17 00:56:32")][-1]
Path(ev/"active-log-delta.txt").write_text("\n".join(log[idx:])+"\n",encoding="utf-8")
print("delta lines",len(log[idx:]))
