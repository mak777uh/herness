import os, subprocess, time, json
from pathlib import Path
exe=r"C:\111\herness-ui-rs\target\debug\herness-ui.exe"
out=r"C:\111\herness-lab\tmp\t340-gtd-reloaded-1477x1014.png"
try: Path(out).unlink()
except FileNotFoundError: pass
env=os.environ.copy()
env.update({"HERNESS_UI_HOME":r"C:\111\herness-lab\tmp\t340-ui-reload-home","HERNESS_ROOT":r"C:\111\herness-lab\tmp\t326-ui-root","HERNESS_UI_GTD":"1","HERNESS_UI_GTD_SELECT":"in-20261218-1701","HERNESS_UI_GTD_CAPTURE_TEXT":"Черновик, который нельзя потерять при внешнем обновлении.","HERNESS_UI_NO_AUTOMIN":"1","HERNESS_UI_REDUCE_MOTION":"1"})
for k in ["HERNESS_UI_GOALMAP","HERNESS_UI_GTD_SCROLL_DETAIL"]: env.pop(k,None)
p=subprocess.Popen([exe,"--root",env["HERNESS_ROOT"],"--screenshot",out,"--size","1181.6x811.2","--screenshot-delay-ms","6500"],env=env)
time.sleep(3.0)
path=Path(env["HERNESS_UI_HOME"])/"data"/"gtd.json"
d=json.loads(path.read_text(encoding="utf-8"))
d["decisions"].append({"item_id":"in-20261218-1701","outcome":"task","why":"Внешний главный агент разобрал идею во время открытой формы; черновик владельца не должен пропасть.","goal_refs":["g-root"],"task_refs":["T-340"],"author":"agent","at":"2026-12-18T14:20:00Z"})
tmp=path.with_suffix(".json.tmp"); tmp.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); tmp.replace(path)
try:
    rc=p.wait(timeout=20)
except subprocess.TimeoutExpired:
    p.kill(); rc="timeout"
print("rc",rc,"out_exists",Path(out).exists(),Path(out).stat().st_size if Path(out).exists() else 0,"decisions",len(d["decisions"]))
