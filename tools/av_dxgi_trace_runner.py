"""T-619 isolated 3-frame process-liveness/return HRESULT trace only. Not a timing or pixel-data result. No private content saved."""
from pathlib import Path
import subprocess,sys,re
src=str(Path(__file__).with_name('av_dxgi_trace.cs').resolve());out=Path(__file__).resolve().parents[1]/'lab/tasks/T-619-evidence/trace-stage.log'
code="Add-Type -TypeDefinition ([IO.File]::ReadAllText('"+src+"'));[Trace619]::Run(3);exit $LASTEXITCODE"
r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',code],capture_output=True,timeout=22)
def txt(data):
 try:return data.decode('utf-16-le' if data.startswith(b'\xff\xfe') else 'utf-8',errors='replace')
 except Exception:return ''
s=txt(r.stdout);e=txt(r.stderr);out.write_text(s+'\n'+e,encoding='utf8');print('native_exit',r.returncode);print(s[:1200]);print(e[:900]);
