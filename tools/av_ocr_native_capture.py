"""T-606 stdout handshake from our own Windows PowerShell WinForms fixture to PrintWindow + actual Tesseract. No external capture."""
from pathlib import Path
import json,sys,subprocess,time,os,argparse,statistics,traceback
sys.path.insert(0,str(Path(__file__).resolve().parent));from av_ocr_ui_probe import copy_owned_client,sha;from av_ocr_metrics import observe
ROOT=Path(__file__).resolve().parents[1]
def run(args):
    sys.path.insert(0,str(args.include_temp));from PIL import Image,ImageStat
    native=args.engine.resolve();assert native.is_file() and native.name.lower()=='tesseract.exe' and (native.parent/'tessdata'/'eng.traineddata').is_file()
    args.output.mkdir(parents=True,exist_ok=True);args.output.joinpath('native-form.txt').write_text('Reference INV-0420. Total $27.00\n',encoding='ascii',newline='\n') # synthetic source document for documentation only; no real save
    ref={'title':'AV Own Invoice','label':'Export saved. Invoice 2026.','edit':'Reference INV-0420. Total $27.00','button':'Save'}
    r={'schema':'agentview.ocr-realapp.r0','status':'RUNNING','scope':'Own fresh fixture process in this Windows PowerShell developer host; real WinForms standard Label/TextBox/Button rendered on native form, client pixels via PrintWindow. Not an independent mature app/exe, no user files/editing/click/save or background capture. Title bar excluded.','reference':ref,'environment':{'runtime':sys.version.split()[0],'pillow':Image.__version__,'native_name':native.name,'native_sha256':sha(native),'tessdata_sha256':sha(native.parent/'tessdata'/'eng.traineddata'),'cli':['PNG','stdout','-l','eng','--oem','3','--psm','3'],'timing_scope':'CLI Popen+communicate per captured PNG; excludes screenshot, Pillow/fixture startup, disk hash, QA and warmups.'},'capture':None,'samples':[]}
    output=args.output/'native-app-results.json'
    def save():
        t=output.with_suffix('.json.tmp');t.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(t,output)
    # cwd is ours; script is our checked read-only exact path; run via -Command like UIA experiment because local execution policy can disallow -File.
    source=(ROOT/'tools/av_own_native_form.ps1').read_text(encoding='utf-8')
    command='& ([scriptblock]::Create((Get-Content -LiteralPath "tools/av_own_native_form.ps1" -Raw -Encoding UTF8)))'
    p=subprocess.Popen(['powershell.exe','-NoProfile','-NonInteractive','-STA','-Command',command],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL)
    try:
        line=p.stdout.readline().decode('utf-8').strip();assert line.startswith('OWN_WINFORMS='),('OWN_STDOUT_MISSING',line,p.stderr.read().decode('utf-8','replace')[:700]);w=json.loads(line[len('OWN_WINFORMS='):]);r['observed_own_fixture']=w;assert w['pid']==p.pid
        rgb,cap=copy_owned_client(w['hwnd'],'printwindow',Image);r['capture']=cap
        if rgb is None or not cap.get('returned') or cap.get('error'):raise RuntimeError('NATIVE_PRINTWINDOW_UNAVAILABLE '+str(cap))
        cap['rgb_extrema']=rgb.getextrema();cap['uniform']=all(a==b for a,b in cap['rgb_extrema']);cap['distinct_rgb_values']=len(rgb.getcolors(maxcolors=rgb.width*rgb.height) or []);cap['channel_mean']=[round(float(x),4) for x in ImageStat.Stat(rgb).mean]
        if cap['uniform']:raise RuntimeError('NATIVE_PRINTWINDOW_UNIFORM '+str(cap['rgb_extrema']))
        f=args.output/'own-winforms.png';rgb.save(f,'PNG');digest=sha(f);cap.update({'png':f.name,'png_sha256':digest,'size':list(rgb.size)})
        def ocr():
            assert sha(f)==digest
            st=time.perf_counter_ns()
            with subprocess.Popen([str(native),str(f),'stdout','-l','eng','--oem','3','--psm','3'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL) as a:
                out,err=a.communicate(timeout=40)
            dt=(time.perf_counter_ns()-st)/1e6
            assert not a.returncode and sha(f)==digest
            return out.decode('utf8','replace'),err.decode('utf8','replace'),dt
        for _ in range(args.warmups):ocr()
        for i in range(args.repeats):
            text,err,ms=ocr();r['samples'].append({'repeat':i+1,'ms':ms,'raw_stdout':text,'raw_hex':text.encode('utf8').hex(),'raw_metrics':{k:observe(v,text) for k,v in ref.items() if k!='title'},'stderr':err});(args.output/f'own-winforms-{i+1}.txt').write_bytes(text.encode('utf8'))
        ts=[x['ms'] for x in r['samples']];r['summary']={'n':len(ts),'min_ms':min(ts),'median_ms':statistics.median(ts),'max_ms':max(ts),'unique_raw_outputs':sorted({x['raw_stdout'] for x in r['samples']})};r['status']='MEASURED_OWN_NATIVE_FORM_CAPTURE';save();return 0
    except Exception as ex:
        r['status']='OCR_UNAVAILABLE_UI_PROBE_ERROR';r['detail']=type(ex).__name__+': '+str(ex)[:280];r['traceback']=traceback.format_exc()[-1200:];save();return 20
    finally:
        try:
            p.wait(timeout=4500)
        except subprocess.TimeoutExpired:
            p.terminate()
            try:p.wait(timeout=2500)
            except subprocess.TimeoutExpired:p.kill();p.wait()
        r['fixture_exit']=p.returncode;save()
    # Record after finally overwrites status: managed output remains, no nonzero normal exit.
def main(argv=None):
    s=argparse.ArgumentParser(description=__doc__);s.add_argument('--engine',type=Path,required=True);s.add_argument('--include-temp',type=Path,required=True);s.add_argument('--output',type=Path,required=True);s.add_argument('--repeats',type=int,default=3);s.add_argument('--warmups',type=int,default=1);return run(s.parse_args(argv))
if __name__=='__main__':raise SystemExit(main())
