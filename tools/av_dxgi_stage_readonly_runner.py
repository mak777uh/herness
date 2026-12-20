"""T-619 full desktop duplicate-output availability/read-only metadata probe. Fresh child native invocations; all result telemetry only."""
import argparse,subprocess,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--frames',type=int,default=20);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if not 1<=a.frames<=50 or not a.output.is_dir():p.error('existing directory, frames1..50')
s=Path(__file__).with_name('av_dxgi_stage_readonly.cs').resolve()
cmd="Add-Type -TypeDefinition ([IO.File]::ReadAllText('"+str(s)+"'));$rc=[StageReadOnly619]::Available("+str(a.frames)+",2);exit $rc"
r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',cmd],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=24)
text=r.stdout.decode('utf-16-le' if r.stdout.startswith(b'\xff\xfe') else 'utf8',errors='replace');err=r.stderr.decode('utf-16-le' if r.stderr.startswith(b'\xff\xfe') else 'utf8',errors='replace');(a.output/'stage-readonly.log').write_text(text+'\n'+err,encoding='utf8');print('exit',r.returncode);print(text[:1200]);print(err[:1300]);raise SystemExit(r.returncode)
