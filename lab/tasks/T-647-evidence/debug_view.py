from pathlib import Path
import sys,traceback
sys.path.insert(0,r'C:\111\herness')
from tools import av_shell_view as v
p=Path(r'C:\111\herness\lab\tasks\T-635-evidence\run\events.jsonl')
try:
    s=v.group_evidence(p,p.with_name('task-report.json')); print([(x['rev'],list(x['elements'].keys())) for x in s]); print(v.see(s[1]));print(v.delta(s[0],s[1]));print(v.brief(s[1]))
except Exception:traceback.print_exc()
