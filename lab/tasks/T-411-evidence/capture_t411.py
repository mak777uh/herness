#!/usr/bin/env python3
"""T-411 temp-home screenshots: Continuous concurrent-failure limit max 15 (default 3, set 15, legacy 50 warning)."""
from __future__ import annotations
import hashlib,json,os,shutil,subprocess,time
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image
ROOT=Path(r"C:\111\herness"); EV=ROOT/"lab/tasks/T-411-evidence"; BASE=Path(r"C:\111\herness-lab\temp-ui-t411")
TEMPLATE=Path(r"C:\111\herness-lab\temp-ui-t380\template"); EXE=Path(r"C:\111\herness-ui-rs\target-t360\release\herness-ui.exe"); SCREENS=EV/"screens"; RAW=BASE/"raw"
STD={"HERNESS_UI_KEEP_LAST":"3","HERNESS_UI_NO_AUTOMIN":"1","HERNESS_UI_REDUCE_MOTION":"1","HERNESS_WARM_PORT":"8799","HERNESS_UI_OPEN_PANEL":"settings","HERNESS_UI_RIGHT_PANEL_SCROLL_Y":"360"}
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def prep(case):
 run=BASE/"runs"/("run-"+case); shutil.rmtree(run,ignore_errors=True); shutil.copytree(TEMPLATE,run)
 p=run/"home/data/state.json"; st=json.loads(p.read_text(encoding="utf-8")); st.setdefault("settings",{}); st.setdefault("continuous",{})
 val=None
 if case=="continuous-fail-limit-set-15": val=15
 elif case=="continuous-fail-limit-legacy-50": val=50
 if val is not None: st["continuous"]["max_consecutive_failures"]=val
 p.write_text(json.dumps(st,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); return run,val
def main():
 SCREENS.mkdir(parents=True,exist_ok=True); RAW.mkdir(parents=True,exist_ok=True); out=[]
 for case,w,h in [("continuous-fail-limit-default-3",1280,1000),("continuous-fail-limit-set-15",1280,1000),("continuous-fail-limit-legacy-50",1280,1000)]:
  run,val=prep(case); raw=RAW/(case+"-raw.png"); raw.unlink(missing_ok=True)
  env={k:v for k,v in os.environ.items() if not k.startswith("HERNESS_")}; env.update({"HERNESS_UI_HOME":str(run/"home"),"HERNESS_ROOT":str(run/"root"),"HERNESS_ENV_DIR":str(run/"env")}); env.update(STD)
  t0=time.time(); p=subprocess.run([str(EXE),"--root",str(run/"root"),"--screenshot",str(raw),"--size",f"{w}x{h}","--screenshot-delay-ms","4000"],env=env,capture_output=True,text=True,timeout=90)
  dest=SCREENS/(case+".png"); raw_size=None
  if raw.exists():
   with Image.open(raw) as im: raw_size=list(im.size); im.resize((w,h),Image.Resampling.LANCZOS).save(dest,optimize=True)
  st=json.loads((run/"home/data/state.json").read_text(encoding="utf-8")); cont=st.get("continuous",{})
  rec={"name":case,"file":f"screens/{case}.png","width":w,"height":h,"raw_size":raw_size,"exit":p.returncode,"elapsed_s":round(time.time()-t0,2),"bytes":dest.stat().st_size if dest.exists() else 0,"sha256":sha(dest) if dest.exists() else "","input_limit":val,"state_limit_after":cont.get("max_consecutive_failures"),"state_enabled":cont.get("enabled"),"stderr_tail":p.stderr[-300:] if p.returncode!=0 else ""}
  out.append(rec); print(case,"input",val,"state_after",rec["state_limit_after"],raw_size,rec["bytes"],"rc",p.returncode); shutil.rmtree(run,ignore_errors=True)
 index={"captured_at_utc":datetime.now(timezone.utc).isoformat(),"task":"T-411 / Continuous consecutive failure limit max 15 screenshots","ui_worktree_head":subprocess.check_output(["git","-C",r"C:\111\herness-ui-rs","rev-parse","HEAD"],text=True).strip(),"exe":str(EXE),"exe_sha256":sha(EXE),"fixture":"synthetic T-345 temp-home/root; Settings panel; default state has no continuous max (default 3); set-15 and legacy-50 fixtures; synthetic only/no production data","cases":out}
 (EV/"capture-manifest.json").write_text(json.dumps(index,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 print("TOTAL",len(out),"failures",sum(1 for x in out if x["exit"]!=0 or x["bytes"]==0)); return 0 if all(x["exit"]==0 and x["bytes"]>0 for x in out) else 1
if __name__=="__main__": raise SystemExit(main())
