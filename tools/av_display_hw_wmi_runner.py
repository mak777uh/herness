"""T-622 read-only hardware inventory with short timeouts: GPU, display, camera and Image PNP classes, no capture or installation."""
from pathlib import Path
import argparse,subprocess,json
p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
assert a.output.is_dir();ps=Path(__file__).with_name('av_display_hw_read.ps1').resolve();cmd="$s=[IO.File]::ReadAllText('"+str(ps)+"',[Text.Encoding]::UTF8);& ([scriptblock]::Create($s))"
try:r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',cmd],capture_output=True,timeout=20)
except subprocess.TimeoutExpired:raise RuntimeError('PNP class inventory timed out in20s; no absence concluded')
def dec(x):return x.decode('utf-16-le' if x.startswith(b'\xff\xfe') else 'utf8',errors='replace')
s=dec(r.stdout);e=dec(r.stderr);(a.output/'pnp-stdout.log').write_text(s,encoding='utf8');(a.output/'pnp-stderr.log').write_text(e,encoding='utf8');print('exit',r.returncode);print(s[:4400]);print(e[:350]);
try:d=json.loads(s);assert isinstance(d.get('cameras'),list) and isinstance(d.get('displays'),list);d['inventory_exit']=r.returncode;(a.output/'display-hw-summary.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
except Exception as ex:raise RuntimeError('no valid PNP inventory output; see logs') from ex
