"""T-619 hardware DXGI metadata probe: C# Add-Type/PInvoke plus pure offline evidence checks, no pixel readback or persistent capture.
Run only with explicit Windows session; numeric timings and rectangle counts only; files written are metadata JSON/logs.
"""
from pathlib import Path
import argparse,json,math,statistics,subprocess,sys


def validate(d,k):
    assert isinstance(d,dict) and isinstance(d.get('ok'),bool)
    if d['ok']:
        assert d['frames']==k and d['frames']>0 and d['pixel_data_readback'] is False and d['pixel_files_written'] is False
        for key in ('dirty_rects_per_frame','move_rects_per_frame','observed_return_counts'):
            assert len(d[key])==k and all(isinstance(x,int) and x>=0 for x in d[key])
        t=d['timings'];assert isinstance(t,dict) and len(t['acquire_samples_us'])==k and len(t['release_frame_samples_us'])==k
        for name in ('acquire','release_frame','last_present_age_host_counter_relation'):
            a=sorted(x for x in t[name+'_samples_us'] if x is not None)
            if a:
                assert a[0]>=0 and a[-1]==t[name+'_max_us']; assert t[name+'_p50_us']==a[(len(a)-1)//2]; assert t[name+'_p95_ceil_rank_us']==a[math.ceil((len(a)-1)*.95)];assert type(t[name+'_p50_us']) is int and type(t[name+'_p95_ceil_rank_us']) is int
        # Never retain pixel bytes in diagnostics. Only descriptive counts appear.
        def clean(x):raise ValueError('forbidden persisted pixel field '+str(x))
        for key in ('pixels','image','png','b64','thumbnail','mouse_samples','pointer_image'):
            if key in d:clean(key)
    elif 'error_hr' in d:assert isinstance(d['error_hr'],str) and d['error_hr'].startswith('0x')
    return d


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--frames',type=int,default=20);p.add_argument('--output',type=Path,required=True);a=p.parse_args(argv)
    if sys.platform!='win32' or not 1<=a.frames<=50:p.error('Windows and frames in [1,50] only')
    a.output.mkdir(parents=True,exist_ok=True)
    code='''$ErrorActionPreference='Stop';$source=Get-Content -LiteralPath $env:HER_T619_CS -Raw -Encoding UTF8;Add-Type -TypeDefinition $source -Language CSharp; $text=''; $rc=[HernessDXGI.Probe]::Run($env:HER_T619_FRAMES,[ref]$text); [IO.File]::WriteAllText($env:HER_T619_OUT,$text,(New-Object Text.UTF8Encoding($false))); exit $rc'''
    env=dict(**__import__('os').environ,HER_T619_CS=str(Path(__file__).with_name('av_dxgi_native.cs').resolve()),HER_T619_FRAMES=str(a.frames),HER_T619_OUT=str((a.output/'dxgi-native.json').resolve()))
    try:r=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',code],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=25,env=env)
    except subprocess.TimeoutExpired:raise RuntimeError('Hardware probe exceeded25 second timeout; no usable timing result. No automatic retry loop.')
    (a.output/'pwsh-build-run.log').write_text((r.stdout or '')+(r.stderr or ''),encoding='utf8')
    if not (a.output/'dxgi-native.json').exists():raise RuntimeError('No native JSON; compiler/native exit '+str(r.returncode)+' see pwsh-build-run.log')
    d=json.loads((a.output/'dxgi-native.json').read_text(encoding='utf8'));validate(d,a.frames);d['native_exit']=r.returncode;d['delivery']=('MEASURED_HARDWARE_DESKTOP_DUPLICATION' if d['ok'] else 'BLOCKED_REAL_HARDWARE_DESKTOP_DUPLICATION');(a.output/'dxgi-summary.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(d['delivery']);return r.returncode
if __name__=='__main__':raise SystemExit(main())
