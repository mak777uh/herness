"""T-619 minimal actual hardware availability check; print stage trace and return code, never claim crash is HRESULT.
No saved screenshot/pixels; observes only count/bytes metadata if duplicate success. Decodes native API errors separately from process exit.
"""
import argparse,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--frames',type=int,default=20);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if not 1<=a.frames<=50 or not a.output.is_dir():p.error('existing directory and max 50 frames')
s=str(Path(__file__).with_name('av_dxgi_minimal_native.ps1').resolve());cmd="$page=[IO.File]::ReadAllText('"+s+"',[Text.Encoding]::UTF8);& ([scriptblock]::Create($page)) -Frames "+str(a.frames)
r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',cmd],capture_output=True,timeout=25)
ns=r.stdout.decode('utf-16-le' if r.stdout.startswith(b'\xff\xfe') else 'utf-8',errors='replace');err=r.stderr.decode('utf-16-le' if r.stderr.startswith(b'\xff\xfe') else 'utf-8',errors='replace');(a.output/'minimal.log').write_text(ns+'\n'+err,encoding='utf8');print('exit',r.returncode);print(ns[:1300]);print(err[:550]);raise SystemExit(r.returncode)
