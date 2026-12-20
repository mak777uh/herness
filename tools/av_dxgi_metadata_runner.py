"""T-619 actual DXGI metadata probe through native structure/count reads; no BMP/D3D11 texture map/PNG or pointer shape readback.
Run bounded requested frames in a fresh process, save JSON counts only. Output does not imply captured pixels/verification.
"""
import argparse,json,math,sys
from pathlib import Path
import subprocess


def check(d,k):
    assert isinstance(d,dict) and isinstance(d.get('ok'),bool) and d['frames_requested']==k and d['pixel_files_written'] is False and d['pixel_data_readback'] is False
    if d['ok']:
        assert d['frames']==k;assert len(d['dirty_rects_per_frame'])==k and len(d['move_rects_per_frame'])==k and len(d['acquire_samples_us'])==k
        for name in ('acquire','release','last_present_age'):
            h=d[name+'_ms'];b=sorted(d[name+'_samples_us']);assert h['samples']==k and b[0]>=0 and h['p50']==b[(k-1)//2] and h['p95_ceil_rank']==b[math.ceil((k-1)*.95)] and h['min']==b[0] and h['max']==b[-1]
        return d
    if 'error_hr' in d:raise ValueError('probe guard rejected unreadable HRESULT; use native exception instead of guessing')
    return d


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--frames',type=int,default=20);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    if sys.platform!='win32' or not 1<=args.frames<=50:ap.error('requires Windows and frames1..50');args.output.mkdir(parents=True,exist_ok=True)
    script=Path(__file__).with_name('av_dxgi_metadata.ps1').resolve()
    # Script is explicit own text, run in-process of a disposable child without modifying execution policy or installing binaries.
    page=f"$s=[IO.File]::ReadAllText('{script}',[Text.Encoding]::UTF8);$cb=[scriptblock]::Create($s);& $cb -Frames {args.frames}"
    try:r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',page],capture_output=True,encoding='utf8',errors='replace',timeout=25)
    except subprocess.TimeoutExpired:raise RuntimeError('DXGI metadata process exceeded25s, no valid latency claim')
    (args.output/'native-driver.log').write_text((r.stdout or '')+(r.stderr or ''),encoding='utf8')
    try:d=json.loads(r.stdout[r.stdout.index('{'):])
    except Exception as e:raise RuntimeError('No valid native JSON; rc='+str(r.returncode)+' see native-driver.log') from e
    try:d=check(d,args.frames)
    except Exception:d['structured_error']='schema/HRESULT inspection rejected; inspect native raw output'; validate_failed(True)
    d['native_exit']=r.returncode;d['delivery']='MEASURED_OWN_SESSION_HARDWARE_DESKTOP_DUPLICATION' if d['ok'] else 'BLOCKED_OR_ERROR'; (args.output/'native-summary.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(d['delivery']);return r.returncode


def validate_failed(_):pass
if __name__=='__main__':raise SystemExit(main())
