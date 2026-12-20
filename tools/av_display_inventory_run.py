"""Run T-622 read-only PNP + interface inventory, no streaming capture. Reads only own script and outputs metadata JSON/logs."""
from pathlib import Path
import argparse,json,subprocess
p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
assert a.output.is_dir();ps=(Path(__file__).with_name('av_display_hw_inventory.ps1')).resolve();page="$s=[IO.File]::ReadAllText('"+str(ps)+"',[Text.Encoding]::UTF8);& ([scriptblock]::Create($s))"
r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',page],capture_output=True,timeout=24)
def decode(v):return v.decode('utf-16-le' if v.startswith(b'\xff\xfe') else 'utf8',errors='replace')
s=decode(r.stdout);e=decode(r.stderr);(a.output/'inventory-stderr.log').write_text(e,encoding='utf8');(a.output/'inventory-stdout.log').write_text(s,encoding='utf8');print('exit',r.returncode);print(e[:400])
try:d=json.loads(s);d.setdefault('inventory_exit',r.returncode);(a.output/'display-hw-summary.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in d.items() if k!='graphics_interface'},ensure_ascii=False,indent=2)[:2400]);print(json.dumps(d.get('graphics_interface',{}),ensure_ascii=False,indent=2)[:3500]);raise SystemExit(0)
except json.JSONDecodeError:print(s[:600]);raise SystemExit(1)
