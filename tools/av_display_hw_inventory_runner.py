"""T-622 read-only host metadata inventory through local PowerShell scriptblock, no policy changed.
No video opens or screen pixels persisted. Hardware records and limitations from enumerated actual interfaces.
"""
from pathlib import Path
import subprocess,json,sys
here=Path(r'C:\111\herness\tools');out=here.parent/'lab/tasks/T-622-evidence';out.mkdir(parents=True,exist_ok=True)
ps=here/'av_display_hw_observe.ps1';cmd="$page=[IO.File]::ReadAllText('"+str(ps)+"',[Text.Encoding]::UTF8);& ([scriptblock]::Create($page))"
try:r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',cmd],capture_output=True,timeout=24)
except subprocess.TimeoutExpired:raise RuntimeError('inventory timeout; no measured availability claims')
def dec(b):return b.decode('utf-16-le' if b.startswith(b'\xff\xfe') else 'utf8',errors='replace')
s=dec(r.stdout);e=dec(r.stderr);(out/'inventory-stdout.log').write_text(s,encoding='utf8');(out/'inventory-stderr.log').write_text(e,encoding='utf8');print('inventory_exit',r.returncode)
try:d=json.loads(s)
except Exception as ex:
 print(e[:8]);print(s[:500]);raise RuntimeError('inventory schema missing; exit='+str(r.returncode)) from ex
d['inventory_exit']=r.returncode;d['powershell_version']=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command','$PSVersionTable.PSVersion.ToString()'],capture_output=True,timeout=6).stdout.decode('utf8','replace').strip();d['execution_scope']='Actual read-only PNP class inventory and native adapter metadata availability; no media stream opened; signature policy not changed.';(out/'display-hw-summary.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(d,ensure_ascii=False)[:4700])
