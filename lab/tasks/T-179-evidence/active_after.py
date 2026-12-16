import json,hashlib,os,time
from pathlib import Path
p=Path(r"C:\Users\Admin\AppData\Local\herness-ui\logs\client.log"); out={"captured_at":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"client_log_size":p.stat().st_size,"client_log_mtime":p.stat().st_mtime,"client_log_sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"note":"lib tests run at 01:03:04 appended 3 test archive/stream log lines to the active UI log; no active run/state/history changes were made by tests"}
Path(r"C:\111\herness\lab\tasks\T-179-evidence\active-after.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); print(out)
