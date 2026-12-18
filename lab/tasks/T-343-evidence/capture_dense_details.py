import os, shutil, subprocess, time, json, hashlib
from pathlib import Path
from PIL import Image
base=Path(r"C:\111\herness-lab\temp-ui-t343"); tmpl=base/"template"; out=Path(r"C:\111\herness\lab\reports\UI-VISUAL-20261218T1700Z\screens"); rawdir=Path(r"C:\111\herness\lab\tasks\T-343-evidence\raw")
exe=r"C:\111\herness-ui-rs\target\debug\herness-ui.exe"
for name,extra in [("dense-result-collapsed",{}),("dense-result-expanded",{"HERNESS_UI_DENSE_EXPAND":"1"})]:
 run=base/"runs"/("run-"+name); 
 if run.exists(): shutil.rmtree(run)
 shutil.copytree(tmpl,run)
 raw=rawdir/(name+"-raw.png"); shot=out/(name+"-1280x720.png")
 for p in (raw,shot):
  if p.exists(): p.unlink()
 env={k:v for k,v in os.environ.items() if not k.startswith("HERNESS_")}
 env.update({"HERNESS_UI_HOME":str(run/"home"),"HERNESS_ROOT":str(run/"root"),"HERNESS_ENV_DIR":str(run/"env"),"HERNESS_UI_KEEP_LAST":"3","HERNESS_UI_NO_AUTOMIN":"1","HERNESS_UI_REDUCE_MOTION":"1","HERNESS_WARM_PORT":"8799","HERNESS_UI_DENSE_TASKS":"1","HERNESS_UI_DENSE_TASK":"T-343"})
 env.update(extra)
 p=subprocess.run([exe,"--root",str(run/"root"),"--screenshot",str(raw),"--screenshot-delay-ms","2500","--size","1280x720"],env=env,capture_output=True,text=True,timeout=40)
 if raw.exists():
  with Image.open(raw) as im:
   im.resize((1280,720),Image.Resampling.LANCZOS).save(shot,optimize=True); print(name,im.size,shot.stat().st_size,p.returncode)
 else: print("FAIL",name,p.returncode,p.stderr[-500:])
 shutil.rmtree(run,ignore_errors=True)
