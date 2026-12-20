"""T-619 bounded native DXGI metadata probe. No screen images written; fixed VRAM texture stays native. Requires explicit existing output DIRECTORY path."""
from pathlib import Path
import argparse,json,sys,subprocess
HERE=Path(__file__).resolve().parent


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--frames',type=int,default=20);parser.add_argument('--output',type=Path,required=True);a=parser.parse_args()
    if sys.platform!='win32' or not 1<=a.frames<=50:parser.error('Windows only and 1..50 frames')
    if not a.output.is_dir():parser.error('output must be an already existing absolute DIRECTORY; no directory creation by runner')
    out=a.output.resolve();ps=HERE/'av_dxgi_metadata.ps1';assert ps.is_file()
    # Direct script block execution under disposable PowerShell process, no changing policy, no registry or installed dependency. JSON only on standard output, diagnostic messages separate.
    command="$ErrorActionPreference='Stop';$page=[IO.File]::ReadAllText('"+str(ps)+"',[Text.Encoding]::UTF8);& ([scriptblock]::Create($page)) -Frames "+str(a.frames)
    try:r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],capture_output=True,encoding='utf8',errors='replace',timeout=25)
    except subprocess.TimeoutExpired:raise RuntimeError('DXGI metadata process exceeded25 s; no frames/timing available')
    (out/'native-streams.log').write_text('stdout bytes: '+str(len(r.stdout or ''))+'\nstderr bytes: '+str(len(r.stderr or ''))+'\n'+(r.stderr or ''),encoding='utf8')
    try:d=json.loads((r.stdout or '').strip())
    except Exception as e:(out/'native-raw-error.txt').write_text((r.stdout or '')+'\n'+(r.stderr or ''),encoding='utf8');raise RuntimeError('No valid native result, rc='+str(r.returncode)) from e
    d['native_exit']=r.returncode;d['delivery']='MEASURED_METADATA_ONLY' if d.get('ok') else 'BLOCKED_OR_ERROR';(out/'native-summary.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(d['delivery']);return r.returncode
if __name__=='__main__':raise SystemExit(main())
