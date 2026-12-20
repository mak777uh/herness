"""T-650 actual own-page browser screenshot diagnostic: proper ephemeral temp absolute file/profile paths and stdout capture. No other apps/UIA."""
from __future__ import annotations
import tempfile,subprocess,sys,time,json
from pathlib import Path
import av_canvas_probe as probe


def call(kind='canvas',size=38,timeout=25):
    e=probe.EDGE;text=probe.TEXT;kind=kind;out=Path(__file__).resolve().parents[1]/'lab/tasks/T-650-evidence'
    with tempfile.TemporaryDirectory(prefix='t650-browsertest-',ignore_cleanup_errors=True) as td:
        tmp=Path(td);target=tmp/f'own-{kind}-{size}.png';profile=tmp/'own-profile';profile.mkdir();url=probe.own_html(kind,text,size);cmd=[str(e),'--headless=new','--disable-gpu','--disable-extensions','--no-first-run','--no-default-browser-check','--disable-background-networking','--disable-component-update','--no-proxy-server','--host-resolver-rules=MAP * ~NOTFOUND','--user-data-dir='+str(profile),'--window-size=1040,420','--force-device-scale-factor=1','--hide-scrollbars','--screenshot='+str(target),'--enable-logging=stderr','--v=0','data:text/html;charset=utf-8,'+__import__('urllib.parse').parse.quote(url)]
        print('START',kind,len(cmd),timeout,flush=True);t=time.perf_counter();p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW)
        try:o,er=p.communicate(timeout=timeout);print('END',kind,'rc',p.returncode,'sec',round(time.perf_counter()-t,1),'png',target.exists(),'stdout',len(o),'stderr',len(er),'last',repr(er[-850:].decode('utf8','replace')),flush=True)
        except subprocess.TimeoutExpired:
            # Only our own child Popen handle, not user Edge instances.
            print('TIMEOUT stopping our child',p.pid,flush=True);p.kill();o,er=p.communicate();print('stopped own',p.returncode,'png',target.exists(),'err tail',repr(er[-650:].decode('utf8','replace')),flush=True)
        if target.exists():
            # Only own generated screenshot. Copy our small screenshot out of temp for inspection before cleanup.
            import shutil
            dest=out/f'own-browser-{kind}-{size}.png';shutil.copyfile(target,dest);print('OWNPNG',str(dest),dest.stat().st_size,flush=True)
if __name__=='__main__':call()
