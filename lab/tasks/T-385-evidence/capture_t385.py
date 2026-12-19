#!/usr/bin/env python3
"""T-385 temp-home screenshots: shared confirm for task/schedule delete/manual finish + undo/archive proof."""
from __future__ import annotations
import hashlib, json, os, shutil, subprocess, time
from datetime import datetime, timezone
from pathlib import Path
from PIL import Image
ROOT=Path(r"C:\111\herness"); EV=ROOT/"lab/tasks/T-385-evidence"; BASE=Path(r"C:\111\herness-lab\temp-ui-t385")
TEMPLATE=BASE/"template"; EXE=Path(r"C:\111\herness-ui-rs\target-t360\release\herness-ui.exe"); SCREENS=EV/"screens"
STANDARD={"HERNESS_UI_KEEP_LAST":"3","HERNESS_UI_NO_AUTOMIN":"1","HERNESS_UI_REDUCE_MOTION":"1","HERNESS_WARM_PORT":"8799","HERNESS_UI_BOARD_OPEN":"all"}
CASES=[
 ("confirm-delete-task-1280x800","1280x800",1280,800,{"HERNESS_UI_T385_CONFIRM":"delete-task"},False),
 ("confirm-delete-schedule-1280x800","1280x800",1280,800,{"HERNESS_UI_OPEN_PANEL":"schedule","HERNESS_UI_T385_CONFIRM":"delete-schedule"},False),
 ("confirm-manual-finish-1280x800","1280x800",1280,800,{"HERNESS_UI_T385_CONFIRM":"manual-finish"},False),
 ("after-delete-task-undo-1280x800","1280x800",1280,800,{"HERNESS_UI_T385_CONFIRM":"delete-task","HERNESS_UI_T385_AUTOCONFIRM":"1"},True),
 ("after-delete-schedule-undo-1280x800","1280x800",1280,800,{"HERNESS_UI_OPEN_PANEL":"schedule","HERNESS_UI_T385_CONFIRM":"delete-schedule","HERNESS_UI_T385_AUTOCONFIRM":"1"},True),
 ("after-manual-finish-1280x800","1280x800",1280,800,{"HERNESS_UI_T385_CONFIRM":"manual-finish","HERNESS_UI_T385_AUTOCONFIRM":"1"},True),
]
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 SCREENS.mkdir(parents=True,exist_ok=True); rawdir=EV/"raw"; rawdir.mkdir(exist_ok=True); out=[]
 for name,logical,w,h,extra,autoconfirm in CASES:
  run=BASE/"runs"/("run-"+name)
  if run.exists(): shutil.rmtree(run)
  shutil.copytree(TEMPLATE,run)
  raw=rawdir/(name+"-raw.png")
  if raw.exists(): raw.unlink()
  env={k:v for k,v in os.environ.items() if not k.startswith("HERNESS_")}
  env.update({"HERNESS_UI_HOME":str(run/"home"),"HERNESS_ROOT":str(run/"root"),"HERNESS_ENV_DIR":str(run/"env")})
  env.update(STANDARD); env.update(extra)
  t0=time.time()
  try:
   p=subprocess.run([str(EXE),"--root",str(run/"root"),"--screenshot",str(raw),"--size",logical,"--screenshot-delay-ms","4000"],env=env,capture_output=True,text=True,timeout=60)
   rc=p.returncode; err=p.stderr
  except subprocess.TimeoutExpired as e: rc=-999; err=str(e)
  raw_size=None
  if raw.exists():
   with Image.open(raw) as im:
    raw_size=list(im.size); dest=SCREENS/(name+".png")
    if im.size!=(w,h): im.resize((w,h),Image.Resampling.LANCZOS).save(dest,optimize=True)
    else: shutil.copyfile(raw,dest)
  dest=SCREENS/(name+".png")
  rec={"name":name,"file":f"screens/{name}.png","width":w,"height":h,"raw_size":raw_size,"logical_size":logical,"env":extra,"exit":rc,"elapsed_s":round(time.time()-t0,2),"bytes":dest.stat().st_size if dest.exists() else 0,"sha256":sha(dest) if dest.exists() else "","stderr_tail":err[-300:] if rc!=0 else ""}
  if autoconfirm:
   data=run/"home"/"data"
   tasks=json.loads((data/"tasks.json").read_text(encoding="utf-8"))
   state=json.loads((data/"state.json").read_text(encoding="utf-8"))
   rec["tasks"]={t["id"]:{"status":t["status"],"verdict":(t.get("result") or {}).get("verdict"),"evidence":(t.get("result") or {}).get("evidence")} for t in tasks.get("tasks",[])}
   rec["schedules"]=[s.get("id") for s in state.get("schedules",[])]
   archive=data/"tasks-archive.jsonl"
   rec["archive_has_deleted_task"]=archive.exists() and "T-300" in archive.read_text(encoding="utf-8")
  out.append(rec)
  print(name,raw_size,dest.stat().st_size if dest.exists() else 0,"rc",rc,rec.get("schedules"))
  shutil.rmtree(run,ignore_errors=True)
 index={"captured_at_utc":datetime.now(timezone.utc).isoformat(),"task":"T-385 / UI P0 destructive actions screenshots","ui_worktree_head":subprocess.check_output(["git","-C",r"C:\111\herness-ui-rs","rev-parse","HEAD"],text=True).strip(),"exe":str(EXE),"exe_sha256":sha(EXE),"fixture":"T-345 temp-home/root + schedule sched-t385-1 (Утренний обзор, enabled) + tasks T-343 in_progress, T-300 pending, completed T-298/T-297; synthetic only; no production data","cases":out}
 (EV/"capture-manifest.json").write_text(json.dumps(index,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 print("TOTAL",len(out),"failures",sum(1 for x in out if x["exit"]!=0 or x["bytes"]==0)); return 0 if all(x["exit"]==0 and x["bytes"]>0 for x in out) else 1
if __name__=="__main__": raise SystemExit(main())
