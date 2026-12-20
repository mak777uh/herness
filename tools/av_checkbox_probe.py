"""T-655 own Checkbutton caption after indicator and ON/OFF classification. Only own HWND capture and own small crops, no user data.
T-652 original crops reused. State frames use new disposable own small window; each PrintWindow sample includes requested native toggle.
"""
from __future__ import annotations
import argparse,hashlib,json,subprocess,time,traceback,statistics,sys
from pathlib import Path
from PIL import Image
import tkinter as tk
import av_ocr_ui_probe as ui

TESS=Path(__import__('os').environ.get('LOCALAPPDATA',''))/'Temp/dsh-t592-ocr/portable/tesseract.exe';LABEL='Auto-export';ROOT=Path(__file__).resolve().parents[1];OLD=ROOT/'lab/tasks/T-652-evidence/run/crops'
OFFSETS=[0,16,18,20,22,24];MODES=['rgb','gray','up2'];PSMS=[6,7,11]


def normalized(s):return ' '.join(str(s).split()).lower()


def suffix_result(raw):
    tok=normalized(raw).split();lead=bool(tok and tok[0] in ('t','f','it'));body=' '.join(tok[1:] if lead else tok);return {'raw':raw,'normalized':normalized(raw),'leading_token':tok[0] if lead and tok else None,'stripped':body,'exact_raw':normalized(raw)==normalized(LABEL),'exact_suffix':body==normalized(LABEL)}


def ocr_file(path,psm,tsv=False):
    args=[str(TESS),str(path),'stdout','-l','eng','--oem','3','--psm',str(psm)] + (['tsv'] if tsv else []);st=time.perf_counter_ns()
    try:r=subprocess.run(args,capture_output=True,timeout=8);ms=(time.perf_counter_ns()-st)/1e6;val=r.stdout.decode('utf8','replace').strip();return {'raw':val,'rc':r.returncode,'ms':ms,'tokens':[tuple(p.split('\t')[:12]) for p in val.splitlines()[1:] if len(p.split('\t'))>=12] if tsv else []}
    except Exception as e:return {'raw':'','rc':None,'ms':(time.perf_counter_ns()-st)/1e6,'error':type(e).__name__}


def crop_prepare(img,offset,mode):
    # Crop starts relative to original captures at fixed x, narrower than label region, no synthetic pixel edits beyond grayscale/up2 exact transform.
    w,h=img.size;assert (w,h)==(130,24);c=img.convert('RGB').crop((offset,0,w,h));gray=c.convert('L');return {'rgb':c,'gray':gray,'up2':gray.resize((gray.width*2,gray.height*2),Image.Resampling.BICUBIC)}[mode]


def indicator_stats(img):
    # Control interior fixed to known geometry of original T652 Tk. Test only own Checkbutton, original indicator clearly empty; no resizing.
    # Native square location inspected from own supplied crop origin [20,100]; fill white inside, dark native border top-left. Probe interior including checked engraving. Multi-color integer thresholds not interpolated.
    rgb=img.convert('RGB');r,g,b=rgb.split();# gray thresholds 220 vs lower
    white=sum(1 for v in r.getdata() if v>=245);dark=sum(1 for v in r.getdata() if v<130);n=w*h
    return {'mean_luma':round(sum(r.getdata())/n,3),'fraction_bright_ge245':white/n,'fraction_dark_lt130':dark/n,'n':n}


def state_measure(E):
    E.mkdir(parents=True,exist_ok=True);root=None;crop=[];raw=b'';failed=[];active=[False]
    try:
        root=tk.Tk();root.withdraw();root.title('T655 own Auto-export checkbox states');root.geometry('360x150+80+80');root.resizable(False,False);root.configure(bg='#f4f4f4');active=[False];var=tk.BooleanVar(root,value=False);label=tk.Checkbutton(root,text=LABEL,bg='#f4f4f4',fg='#101010',selectcolor='#ffffff',activebackground='#f4f4f4',disabledforeground='#888888',font=('Segoe UI',11),variable=var);label.place(x=20,y=30);root.deiconify();root.lift();root.update_idletasks();root.update()
        def pump(n=4):
            for _ in range(n):root.update_idletasks();root.update();time.sleep(.025)
        pump(6);bbox=label.winfo_geometry();rx=20;ry=30;rw=140;rh=36
        def sample(tag):
            pump(2);im,meta=ui.copy_owned_client(root.winfo_id(),'printwindow',Image);assert im is not None and meta.get('returned'),meta
            frame=im.convert('RGB');full=E/f'{tag}_ownframe.png';frame.save(full);# capture only entire own tiny Tk window, no third-party pixels.
            whole=frame.crop((rx,ry,rx+rw,ry+rh));whole.save(E/f'{tag}_whole.png');color=whole.crop((0,0,18,24));color.save(E/f'{tag}_indicator_rgb.png');gray=color.convert('L');gray.save(E/f'{tag}_indicator_gray.png');stats=indicator_stats(gray);capture={'tag':tag,'intended_state':'ON' if var.get() else 'OFF','native_tk_semantic_value':bool(var.get()),'verification':'self-controlled test fixture expected state; cached PrintWindow PNG of own Tk window is source','whole_size':[rw,rh],'indicator_box_relative':[0,0,18,24],'indicator_luma':stats,'PrintWindow_meta':meta,'own_full_sha256':hashlib.sha256(full.read_bytes()).hexdigest()};crop.append(capture);print('STATE',tag,capture['intended_state'],stats,flush=True);return whole
        whole=sample('initial-off')
        for i in range(5):
            var.set(True);pump(4);whole=sample(f'on-{i+1}');color=whole.crop((0,0,18,24));color.resize((36,48),Image.Resampling.BICUBIC).save(E/f'on-{i+1}_indicator_up2.png');pre=E/f'on-{i+1}_prefix.png';whole.save(pre);suffix=[{'mode':m,'psm':p,**suffix_result(ocr_file(whole.crop((16,0,140,36)),p)['raw'])} for m in ['rgb'] for p in PSMS];capture[-1]['prefix_ocr']=suffix
            var.set(False);pump(4);whole=sample(f'off-{i+1}');whole.crop((16,0,140,36)).save(E/f'off-{i+1}_caption.png');capture[-1]['prefix_ocr']=[{'mode':'rgb','psm':p,**suffix_result(ocr_file(whole.crop((16,0,140,36)),p)['raw'])} for p in PSMS];whole.crop((0,0,18,24)).convert('L').resize((36,48),Image.Resampling.BICUBIC).save(E/f'off-{i+1}_indicator_up2.png')
        return crop
    finally:
        if root is not None:
            try:root.destroy()
            except Exception:pass


def old_crop_measure(args):
    results=[];E=Path(args.output);E.mkdir(parents=True,exist_ok=True);out=E/'old-t652-derived';out.mkdir(exist_ok=True)
    for i in range(5):
        source=OLD/f'f{i}_check_rgb.png';assert source.is_file(),source;orig=Image.open(source).convert('RGB');sha=hashlib.sha256(source.read_bytes()).hexdigest();assert orig.size==(130,24);assert indicator_stats(orig.crop((0,0,18,24)).convert('L'))['fraction_bright_ge245']>.6;entry={'frame':i,'source':str(source.relative_to(ROOT)),'source_sha256':sha,'original_size':list(orig.size),'native_leading_glyph_present':True,'relative_box_after_x':{},'summaries':[]}
        for off in OFFSETS:
            for mode in MODES:
                im=crop_prepare(orig,off,mode);relative=E/f'cropped-f{i}-{off}-{mode}.png';im.save(relative);entry['relative_box_after_x'][off]=[off,0,130,24];urlas=[];for_idx=[]
                for psm in PSMS:
                    if im.size[1]<32 and psm==7 and off not in (16,20,24):continue
                    r=ocr_file(relative,psm);sc=suffix_result(r['raw']);sc.update({'frame':i,'offset':off,'mode':mode,'psm':psm,'ms':r['ms'],'rc':r['rc'],'ocr':'subprocess native stdout','not_written_pixels':str(relative.relative_to(ROOT))});results.append(sc);urlas.append(sc)
            entry['summaries'].append({'offset':off,'results':[{k:r[k]for k in ['mode','psm','raw','exact_raw','exact_suffix','ms','rc']} for r in results if r['frame']==i and r['offset']==off]});print('CAPTION',i,off,[(r['mode'],r['psm'], r['raw'])for r in results if r['frame']==i and r['offset']==off],flush=True)
        # Raw included baseline metric is from real existing file with T652 footprint; no clipping there.
        r=ocr_file(source,6);entry['baseline_0px']=suffix_result(r['raw']);entry['baseline_0px']['ms']=r['ms'];entry['baseline_0px']['rc']=r['rc'];print('BASELINE',i,repr(r['raw']),flush=True);entry['leading_multicolor']=indicator_stats(orig.crop((0,0,18,24)).convert('L'));# no later clipping, full original path used.
        (E/'caption-results.json').write_text(json.dumps({'schema':'herness.checkbox.caption.r0','scope':'Own T652 original Checkbutton samples f0..f4, clipped starts0/16/18/20/22/24px and RGB/gray/up2 transforms. Native fresh Tesseract actual outputs; suffix postprocess separately disclosed, not visual proof.','regions':entry['relative_box_after_x'],'frames':[entry],'results':results,'notes':['Original T652 evidence not modified. Derived crops and JSON only.','Exact raw label equality is primary. Leading T/F/IT token dropping is an explicitly lossy suffix test and can conceal misrecognition of real word prefix; state cannot be inferred safely from loose suffix alone.']},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return results


def state_measure_summary(E):
    out=state_measure(E);(E/'state-results.json').write_text(json.dumps({'scope':'Five independent requested ON->OFF cycles with own Tk Checkbutton natural pixels; one initial OFF, five after native variable toggles. PrintWindow own only. No user data. Indicator heuristic was diagnostic: measure native filled interior not OCR.','captures':out,'classifier_after_calibration':'TO BE FILLED by separate stdlib classifier scope validation, not hidden here'},ensure_ascii=False,indent=2)+'\n',encoding='utf8');return out


def arg_run(args):
    E=Path(args.output);E.mkdir(parents=True,exist_ok=True);try:
        if args.mode in ('caption','all'):old_crop_measure(args)
        if args.mode in ('state','all'):state_measure_summary(E)
        return 0
    except Exception as ex:(E/'error.json').write_text(traceback.format_exc()[-2100:],encoding='utf8');return 2
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--mode',choices=['caption','state','all'],default='all');a=p.parse_args();raise SystemExit(arg_run(a))
