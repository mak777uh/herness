"""T-619 small-shell read-only DXGI availability probe. No pixel readback/image saved or actions. Diagnostics don't infer WGC support."""
from pathlib import Path
import argparse,subprocess
p=argparse.ArgumentParser();p.add_argument('--frames',type=int,default=20);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if not 1<=a.frames<=50 or not a.output.is_dir():p.error('existing output directory and1..50 frames')
s=str(Path(__file__).with_name('av_dxgi_stage_probe.ps1').resolve());cmd="$s=[IO.File]::ReadAllText('"+s+"',[Text.Encoding]::UTF8);& ([scriptblock]::Create($s)) -Frames "+str(a.frames)
r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',cmd],capture_output=True,encoding='utf8',errors='replace',timeout=24)
(a.output/'results.log').write_text((r.stdout or '')+(r.stderr or ''),encoding='utf8');print('native_exit',r.returncode);print((r.stdout or '')[:1800]);print((r.stderr or '')[:1600]);raise SystemExit(r.returncode)
