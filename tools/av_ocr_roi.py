"""T-605 saved synthetic Tk PNG ROI experiment: fixed button ROI + Lanczos/threshold/PSM. No screen capture/input/network.

Run with explicit temp Pillow path and temp Tesseract; Python3.13 -B tools/av_ocr_roi.py --engine ... --include-temp ... --output ...
The lower region is defined a priori from T-600 UI geometry (not OCR-bound), preserving full region and ample margin.
No text normalization, deletion of unknown characters, rescaling via interpolation other than labels stated. Diagnostics only.
"""
from __future__ import annotations
import argparse
from collections import defaultdict
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys
import time
import traceback

sys.path.insert(0,str(Path(__file__).resolve().parent))
from av_ocr_metrics import observe,cer,whitespace_word_bag_recall

ROOT=Path(__file__).resolve().parents[1]
DEFAULT_INPUT=ROOT/'lab/tasks/T-600-evidence/matrix/ocr-scale-results.json'
# y=90 is fixed below observed 14/20pt label layout, includes size-10 button and generous blank space. No per-result crop.
# x=0..299 same fixed left margin, not tailored to misread button width. Coordinates relative to original 880x190 capture.
ROI=(0,90,300,190)
VARIANT_DECISION='t600_saved_png_only_not_recapture_not_final_ui_recommendation'

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()


def transforms(Image,ImageOps):
    def twice(im):return im.resize((im.width*2,im.height*2),Image.Resampling.LANCZOS)
    def thr(im,v):
        gray=ImageOps.grayscale(im);return gray.point(lambda a:255 if a>=v else 0)
    return {'native_roi':lambda im:im,'lanczos2':twice,'lanczos3':lambda im:im.resize((im.width*3,im.height*3),Image.Resampling.LANCZOS),'gray_contrast':lambda im:ImageOps.autocontrast(ImageOps.grayscale(im),cutoff=1),'strong_th187_lanczos3':lambda im:thr(twice(im),187).resize((im.width*3,im.height*3),Image.Resampling.LANCZOS),'lanczos3_gray_th110':lambda im:thr(im.resize((im.width*3,im.height*3),Image.Resampling.LANCZOS),110)}


def make_jobs():
    # All transforms only on frozen original ROI. PSM sweep includes multi/sparse/single-block/single-line; no English dictionary errors.
    configs=[]
    for method in ['native_roi','lanczos2','lanczos3','gray_contrast','strong_th187_lanczos3','lanczos3_gray_th110']:
        for psm in [3,6,7,11,12]:configs.append((method,psm))
    return configs


def ocr(engine,path,psm,lang):
    p=subprocess.Popen([str(engine),str(path),'stdout','-l',lang,'--oem','3','--psm',str(psm)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL)
    start=time.perf_counter_ns()
    try:out,err=p.communicate(timeout=30)
    except subprocess.TimeoutExpired:
        p.kill();p.communicate();raise
    # Put timing at complete call; for benchmark recorded times use wrapper outside this function.
    if p.returncode:raise RuntimeError('tesseract exit='+str(p.returncode)+' '+err.decode('utf8','replace')[:160])
    return out.decode('utf8','replace'),err.decode('utf8','replace'),(time.perf_counter_ns()-start)/1e6


def score(raw,button):
    # Metrics raw no trim, replace or OCR repair. Diagnostic token/word recall ignores order but all characters contribute to CER.
    metrics=observe(button,raw)
    compact=raw.replace('\r\n',' ').strip() # explicit transcript view for summary display ONLY, tests recompute against raw stdout.
    return {'raw_stdout':raw,'metrics':metrics,'normalized':False,'print_view':compact}


def run(args):
    sys.path.insert(0,str(args.include_temp))
    from PIL import Image,ImageOps,ImageDraw
    source=json.loads(args.input.read_text(encoding='utf-8'));base=source['cases']
    assert len(base)==36 and not source['errors']
    engine=args.engine.resolve()
    assert (engine.parent/'tessdata'/'eng.traineddata').is_file();assert sha(engine)==source['environment']['native_sha256'];assert sha(engine.parent/'tessdata'/'eng.traineddata')==source['environment']['tessdata_sha256']['eng']
    args.output.mkdir(parents=True,exist_ok=True);image_dir=args.output/'images';image_dir.mkdir(exist_ok=True)
    d={'schema':'agentview.ocr-roi.r0','status':'RUNNING','source':{'manifest':args.input.relative_to(ROOT).as_posix(),'manifest_sha256':sha(args.input),'frozen_png_only':True,'selected_size':list(args.sizes),'source_cases':len(base),'no_recapture':True},'roi':{'box_xyxy':list(ROI),'rationale':'fixed lower-left margin of original 880x190 Tk fixture for all sizes, not chosen from expected response/ocr; no button-bound edge detection. Cropping removes a label and may lose content in real app.','resampling_scope':'Variant params only output transforms, do NOT imply clear whole-window recognition.'},'environment':{'python':sys.version.split()[0],'pillow':Image.__version__,'native':source['environment']['native_version'],'engine_sha256':sha(engine),'eng_tessdata_sha256':source['environment']['tessdata_sha256']['eng'],'cli':'tesseract.exe PNG stdout -l LANG --oem 3 --psm PSM','normalization':'none; all extra/crlf/ascii transcripts count in the button-only CER.','timing_scope':'ms one native CLI call after load; excludes image acquisition, preprocessing, PNG save, test fixture, open/Pillow init/secops, QAs; 1 measured invocation/config here; not UI time.'},'variants':[],'cases':[],'errors':[]}
    def save():
        path=args.output/'roi-results.json';t=path.with_suffix('.json.tmp');t.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8');os.replace(t,path)
    selectors=[c for c in base if c['size'] in args.sizes]
    try:
        for c in selectors:
            id=c['key'];original=ROOT/'lab/tasks/T-600-evidence/matrix'/c['output']['png'];matched=sha(original);assert matched==c['output']['sha256']
            raw_original=c['samples'][0]['raw_stdout'] or c['samples'][0]['raw_stdout'];assert sha(original)==matched
            record={'config_id':id,'button_reference':c['button'],'label_reference':c['label'],'ocr_lang':c['ocr_lang'],'size':c['size'],'font':c['family'],'theme':c['theme'],'source_png_sha256':matched,'baseline_whole_client':{'raw_stdout':raw_original,'metrics':observe(c['button'],raw_original),'note':'T-600 saved full-client raw CLI output; no retake, not a crop-comparable baseline unless re-run on identical ROI.'},'roi_candidates':[]};d['cases'].append(record)
            try:
                with Image.open(original) as src:
                    src.load();rgba=src.convert('RGB');assert rgba.size==(880,190);roi=rgba.crop(ROI)
                for v,(family,psm) in enumerate(make_jobs()):
                    code=f'{v:02d}-{family}-psm{psm}';img=transforms(Image,ImageOps)[family](roi);out=image_dir/f'{v:02d}-{family}.png'
                    img.save(out,'PNG');digest=sha(out)
                    assert img.width>=roi.width and img.height>=roi.height
                    err=None;raw=None;ms=None
                    path=out
                    if not path.is_file():
                        raise RuntimeError('missing variant PNG '+family)
                    ti=time.perf_counter_ns()
                    cmd=[str(engine),str(path),'stdout','-l',c['ocr_lang'],'--oem','3','--psm',str(psm)]
                    with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL) as p:
                        outb,errb=p.communicate(timeout=30)
                    ms=(time.perf_counter_ns()-ti)/1e6
                    if p.returncode:raise RuntimeError('tesseract exit='+str(p.returncode)+' '+errb.decode('utf8','replace')[:130])
                    raw=outb.decode('utf8','replace');metrics=observe(c['button'],raw)
                    record['roi_candidates'].append({'family':family,'psm':psm,'mode':'RGB' if family in ['native_roi','lanczos2','lanczos3'] else ('L' if family=='gray_contrast' else 'L' if family in ['strong_th187_lanczos3','lanczos3_gray_th110'] else str(img.mode)),'command':cmd[1:],'processed_png':out.relative_to(args.output).as_posix(),'sha256':digest,'dimensions':list(img.size),'ms':ms,'raw_stdout':raw,'raw_hex':outb.hex(),'metrics_vs_button_raw':metrics,'raw_cer':metrics['cer'],'raw_word_recall':metrics['whitespace_word_bag_recall'],'error':err})
                save()
            except Exception as ex:
                record['error']=type(ex).__name__+': '+str(ex)[:300];d['errors'].append({'case':id,'detail':record['error']});save()
        # Pair every ROI attempt with measured ROI baseline under same psm. Compare tokens against button reference in isolation.
        # No ROI candidate is a demonstrated fix if raw output contains extra words or empty output; report exact values and positives only.
        best=[];byfamily={}
        for family,psm in make_jobs():
            rows=[]
            for case in d['cases']:
                hit=[x for x in case['roi_candidates'] if x['family']==family and x['psm']==psm]
                if hit:rows.append((case,hit[0]))
            if rows:
                exact=[c['config_id'] for c,x in rows if x['raw_stdout'].strip('\r\n')==c['button_reference']]
                zero=[c['config_id'] for c,x in rows if x['raw_cer']==0]
                byfamily[f'{family}/psm{psm}']={'n':len(rows),'zero_raw_cer':len(zero),'stripped_crlf_exact_button_only':len(exact),'mean_raw_button_cer':sum(x['raw_cer'] for c,x in rows)/len(rows),'mean_word_recall':sum(x['raw_word_recall'] for c,x in rows)/len(rows),'empty_output':sum(not x['raw_stdout'] for c,x in rows)}
        d['variants']=byfamily;d['errors']=d['errors'];d['status']='RECORDED_COMPARISON_REQUIRES_REPORT';save();return 0 if not d['errors'] else 2
    except Exception as ex:
        d['errors'].append({'fatal':type(ex).__name__+': '+str(ex)[:260]});d['traceback']=traceback.format_exc()[-1400:];save();return 2


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--engine',type=Path,required=True);p.add_argument('--include-temp',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--input',type=Path,default=DEFAULT_INPUT);p.add_argument('--sizes',nargs='+',type=int,default=[10]);return run(p.parse_args(argv))

if __name__=='__main__':raise SystemExit(main())
