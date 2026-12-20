"""T-606 measured WinForms screenshot validation: independent rendered regions observed ONLY at x=20,y=24 within PRE-CALL observed no-win10 client rectangle.
This is NOT a full client format claim; explicit crop reduces known geometry error after browser-less WinForms screenshot test. Own fresh HWND only.
"""
from pathlib import Path
import sys,json,subprocess,time,os,statistics,traceback,hashlib,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent));from av_ocr_ui_probe import copy_owned_client,sha;from av_ocr_metrics import observe
ROOT=Path(__file__).resolve().parents[1]
def run(args):
    sys.path.insert(0,str(args.include_temp));from PIL import Image,ImageStat
    native=args.engine.resolve();assert native.name.lower()=='tesseract.exe' and (native.parent/'tessdata'/'eng.traineddata').is_file() and sha(native)
    args.output.mkdir(parents=True,exist_ok=True);ref={'title':'AV Own Invoice','label':'Export saved. Invoice 2026.','edit':'Reference INV-0420. Total $27.00','button':'Save'}
    r={'schema':'agentview.ocr-realapp.r0','status':'RUNNING','scope':'Own native Controls on standard WinForms form, no foreign app/files; nonClientRendered=True deliberately proved our actual screenshot. Geometry crop x20,y24 ROI only, not a general content-format fix. Real normal Size.Area remains to be tested; no user window save or click.','reference':ref,'environment':{'python':sys.version.split()[0],'pillow':Image.__version__,'native_sha256':sha(native),'tessdata_sha256':sha(native.parent/'tessdata'/'eng.traineddata'),'psm':3,'oem':3},'trials':[]};output=args.output/'native-correction-results.json'
    def save():
        j=output.with_suffix('.json.tmp');j.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8');os.replace(j,output)
    for style in ['clip','none']:
        row={'original_capture_style':style,'status':'NOT_MEASURED'};r['trials'].append(row);save()
        # Use fixed geometry only; complete rendered client crop is measured from raw saved PNG before OCR.
        ps=(ROOT/'tools'/'av_own_native_form.ps1').read_text(encoding='utf8')
        if style=='none':ps=ps.replace("$form.FormBorderStyle=[System.Windows.Forms.FormBorderStyle]::FixedSingle", "$form.FormBorderStyle=[System.Windows.Forms.FormBorderStyle]::None")
        # Same controlled fixture (Set AutoScaleMode only for None check? default differences recorded actual bounds).
        script=args.output/f'own-form-{style}.ps1';script.write_text(ps,encoding='utf8')
        cmd='& ([scriptblock]::Create((Get-Content -LiteralPath '+repr(script.as_posix())+' -Raw -Encoding UTF8)))'
        p=subprocess.Popen(['powershell.exe','-NoProfile','-NonInteractive','-STA','-Command',cmd],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL)
        try:
            line=p.stdout.readline().decode('utf8').strip();assert line.startswith('OWN_WINFORMS='),('NO_WINFORMS',line,p.stderr.read().decode('utf8','replace')[:200]);w=json.loads(line[len('OWN_WINFORMS='):]);row['observed_fixture']=w;assert w['pid']==p.pid
            rgb,cap=copy_owned_client(w['hwnd'],'printwindow',Image);row['raw_capture']=cap
            if rgb is None or not cap.get('returned'):raise RuntimeError('No capture '+str(cap))
            rgb=rgb.convert('RGB');cap['extrema']=rgb.getextrema();cap['rgb_values']=len(rgb.getcolors(maxcolors=rgb.height*rgb.width) or [])
            if all(a==b for a,b in cap['extrema']):raise RuntimeError('Uniform own capture')
            rawpath=args.output/f'own-raw-{style}.png';rgb.save(rawpath,format='PNG');row['raw_capture'].update({'png':rawpath.name,'sha256':sha(rawpath),'size':list(rgb.size)})
            # PRE-CALL crop dimensions chosen from non-wholesome process initial measured geometry, not OCR text.
            box=(20,24,520,174);cropped=rgb.crop(box);out=args.output/f'own-content-{style}.png';cropped.save(out,'PNG');digest=sha(out);row['roi']={'xyxy':box,'png':out.name,'sha256':digest,'size':list(cropped.size)}
            def ocr():
                before=time.perf_counter_ns()
                with subprocess.Popen([str(native),str(out),'stdout','-l','eng','--oem','3','--psm','3'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL) as t:
                    raw,errt=t.communicate(timeout=40)
                ms=(time.perf_counter_ns()-before)/1e6
                if t.returncode or sha(out)!=digest:raise RuntimeError('OCR error/input changed')
                return raw.decode('utf8','replace'),errt.decode('utf8','replace'),ms
            for _ in range(1):ocr()
            samples=[]
            for i in range(3):
                text,err,ms=ocr();samples.append({'repeat':i+1,'ms':ms,'raw_stdout':text,'raw_sha256':hashlib.sha256(text.encode('utf8')).hexdigest(),'metrics':{k:observe(v,text) for k,v in ref.items() if k!='title'},'stderr':err})
            row['samples']=samples;row['status']='MEASURED_OWN_NATIVE_CONTENT_CROP';row['summary']={'n':len(samples),'min_ms':min(s['ms'] for s in samples),'median_ms':statistics.median(s['ms'] for s in samples),'max_ms':max(s['ms'] for s in samples),'raw_unique':sorted({s['raw_stdout'] for s in samples})};save()
        except Exception as ex:
            row['status']='ERROR';row['detail']=type(ex).__name__+': '+str(ex)[:230];row['traceback']=traceback.format_exc()[-1100:];save()
        finally:
            try:p.wait(timeout=4000)
            except subprocess.TimeoutExpired:
                p.terminate()
                try:p.wait(timeout=2200)
                except subprocess.TimeoutExpired:p.kill();p.wait()
            row['fixture_exit']=p.returncode;save()
    r['status']='RECORDED_OWN_WINFORMS_VARIANTS';save();return 0
def main(argv=None):
    s=argparse.ArgumentParser(description=__doc__);s.add_argument('--engine',type=Path,required=True);s.add_argument('--include-temp',type=Path,required=True);s.add_argument('--output',type=Path,required=True);return run(s.parse_args(argv))
if __name__=='__main__':raise SystemExit(main())
