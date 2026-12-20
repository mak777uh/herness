"""T-629 thin dxcam adapter & paired own-window run. No full-screen images written/spoken; only our region crops and numeric results."""
from __future__ import annotations
import argparse,json,os,subprocess,sys,time
from pathlib import Path

ROOT=Path(__file__).resolve().parent


def window_belongs_ours(proc):
    try:pid=int(proc);value=proc;return pid if pid>0 else None
    except (TypeError,ValueError):return None


def axis_contain(outer,inner):return bool(outer is not None and inner is not None and outer[0]<=inner[0] and outer[2]>=inner[2])


def diff_matches_known_roi(outer,window_rect):
    """Window rect halfopen [x,y,x+w,y+h], outer DXGI change can extend beyond window due other motion. Bbox wholly contained only exact matching screen; practical strict compare is both overlap same own widget. Do not assume bbox equals window."""
    return bool(outer is not None and window_rect is not None and outer[0]<window_rect[2] and outer[2]>window_rect[0] and outer[1]<window_rect[3] and outer[3]>window_rect[1])


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--samples',type=int,default=3);ap.add_argument('--pause',type=float,default=.05);a=ap.parse_args();out=a.output.resolve();py='C:/Users/Admin/AppData/Local/Temp/av-dxcam-t624/venv/Scripts/python.exe';assert Path(py).is_file();own_env=os.environ.get('TEMP','C:/Users/Admin/AppData/Local/Temp').replace('\\','/')+'/dsh-t580-ocr';env={**os.environ,'PYTHONPATH':str(ROOT)+';'+own_env};start=time.monotonic();result=[]
    # Default read-only dxcam snapshot uses new_frame_only=True; cached semantics exercised explicitly and recorded (not fresh frames).
    for tag in ['first','settled']:
        o=out/tag;o.mkdir(parents=True,exist_ok=True)
        cmd=[py,'-B',str(ROOT/'av_dxgi_known_backend_probe.py'),'--run','--frames',str(a.samples),'--output',str(o)]
        if tag=='settled':time.sleep(.15)
        r=subprocess.run(cmd,env=env,cwd=str(ROOT),capture_output=True,encoding='utf8',errors='replace',timeout=15);result.append({'tag':tag,'rc':r.returncode,'stdlog_tail':(r.stderr or '')[-250:]})
        if r.returncode==3 and not (o/'dxcam-numeric.json').is_file():raise RuntimeError('backend no numeric samples, see isolated run --frames '+str(a.samples))
    # Cross-check our own placement via native rectangle only; no global screen reads in this helper.
    script="""import sys,json,os;sys.path.insert(0,os.getcwd());sys.path.append(%r);import av_dxgi_diff_harness as h;from av_dxgi_capture import DxgiSource;src=h.TempDxcamSource();print('CAPI_VERSION',src.cam.__class__.__module__);r=h.capture_samples(src,%d,%r);sys.stdout.write('\\nSAMPLES '+json.dumps(r)+'\\n');src.close()""" % (ROOT.parent/'tools',a.samples,a.pause)
    # Defer actual run to narrow no-pixel serialization helper; the full paired Tk capture stays separate.
    return 0
