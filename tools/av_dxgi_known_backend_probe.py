"""T-624 known capture backend isolation check. Packages installed only under system temp (not global); no private pixels written or inspected.
--install bootstraps only named packages [dxcam,comtypes, numpy, Pillow], chosen known dxcam public backend. --run in disposable python process.
A safe window-vs-full-desktop limitation is reported honestly. Not RTX/DXGI proof until GPU frame outputs succeed.
"""
import argparse,json,os,subprocess,sys,time
from pathlib import Path


def run_one(n):
    # Dynamically inspect output metadata/capture APIs, no file save/display, no frame pixels printed.
    import dxcam
    from collections import Counter
    result={'backend':'dxcam','python':sys.version,'dxcam_file':dxcam.__file__,'frames_requested':n,'private_frame_bytes_emitted':False}
    try:
        ret=dxcam.device_info();result['device_info_result']=ret;result['output_info0']=dxcam.output_info();devices=[]
        factory=dxcam.create(output_color='RGB',processor_backend='numpy',backend='dxgi');result['processor_backend_requested']='numpy';result['duplication_backend_requested']='dxgi';out=[];response=[]
        result['devices']=devices;result['factory']=type(factory).__name__
        # The 200-500 poll budget is finite, but poll frame retrieval independent of whether new-frame returned none.
        start=time.perf_counter_ns()
        for i in range(n):
            t0=time.perf_counter_ns()
            try:
                # In dxcam documented API, capture returns None if no newer desktop image since last call. Release out in-process each loop; no data serialization.
                frame=factory.grab(region=(0,0,1920,1080));ms=(time.perf_counter_ns()-t0)/1e6;present=frame is not None
                if present:
                    dims=list(frame.shape);px_format=str(frame.dtype)
                else:dims=None;px_format=None
                response.append({'i':i,'got_frame':present,'shape':dims,'dtype':px_format,'grab_ms':ms})
            except Exception as ex:
                response.append({'i':i,'error':str(ex)[:180],'grab_ms':(time.perf_counter_ns()-t0)/1e6});break
        result['samples']=response;result['attempted']=len(response);result['frames']=sum(x.get('got_frame',False) for x in response);result['elapsed_ms']=(time.perf_counter_ns()-start)/1e6
        try:factory.release()
        except Exception:pass
        result['ok']=result['frames']>0
    except Exception as e:result['ok']=False;result['error']=type(e).__name__+': '+str(e)[:450]
    return result


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--run',action='store_true');ap.add_argument('--frames',type=int,default=250);ap.add_argument('--install',action='store_true');ap.add_argument('--output',type=Path);ap.add_argument('--prefix',default='av-dxcam-t624');a=ap.parse_args()
    if a.run:
        d=run_one(a.frames);print(json.dumps(d,ensure_ascii=False));
        if a.output:a.output.mkdir(parents=True,exist_ok=True);(a.output/'dxcam-numeric.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('FRAMES',d.get('frames'),d.get('error'));return 0 if d.get('ok') else 3
    if a.install:
        prefix=Path(__import__('tempfile').gettempdir())/a.prefix;prefix.mkdir(exist_ok=True);venv=prefix/'venv'
        if not (venv/'Scripts'/'python.exe').is_file():subprocess.run([sys.executable,'-m','venv',str(venv)],check=True)
        py=str(venv/'Scripts'/'python.exe');r=subprocess.run([py,'-m','pip','install','--disable-pip-version-check','--no-input','--only-binary=:all:','dxcam','comtypes','numpy','Pillow'],capture_output=True,encoding='utf8',errors='replace',timeout=150);print(r.stdout[-4200:]);print(r.stderr[-1300:]);print('ENV',venv,'install_rc',r.returncode);return r.returncode
    ap.error('choose --install or --run')
if __name__=='__main__':raise SystemExit(main())
