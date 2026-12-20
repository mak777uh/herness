"""T-608 actual own-Tk OCR comparison: native high-DPI re-render versus post-capture processing. No foreign windows/input/network.

Explicit temp Pillow/Tesseract required. Results are deliberately diagnostic (char whitelists are lexical constraints); never runtime.
"""
from __future__ import annotations
import argparse,ctypes as c
from ctypes import wintypes as w
import hashlib,json,os,statistics,subprocess,sys,time,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from av_ocr_ui_probe import copy_owned_client,sha
from av_ocr_metrics import observe

W,H=800,270
BASE_SCALING=96/72
LIGHT='#e9eff5';DARK='#18263b'


def cli(engine,path,lang,psm,whitelist=False,oem=1):
    command=[str(engine),str(path),'stdout','-l',lang,'--oem',str(oem),'--psm',str(psm)]
    if whitelist:command+=['-c','tessedit_char_whitelist=Save']
    start=time.perf_counter_ns()
    with subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL) as p:
        outb,errb=p.communicate(timeout=35)
    ms=(time.perf_counter_ns()-start)/1e6
    if p.returncode:raise RuntimeError('OCR_NONZERO '+str(p.returncode)+' '+errb.decode('utf8','replace')[:160])
    text=outb.decode('utf8','replace')
    return {'raw_stdout':text,'raw_hex':outb.hex(),'ms':ms,'native_cli':command[1:],'diagnostic_stderr':errb.decode('utf8','replace')}


def variant(Image,ImageFilter,ImageOps,pic,ops):
    im=pic.convert('RGB')
    for op in ops:
        if op.startswith('x'):im=im.resize((im.width*int(op[1:]),im.height*int(op[1:])),Image.Resampling.LANCZOS)
        elif op=='sharp':im=im.filter(ImageFilter.UnsharpMask(radius=1.1,percent=160,threshold=2))
        elif op=='invert':im=ImageOps.invert(im)
        elif op=='grayscale':im=ImageOps.grayscale(im)
        elif op.startswith('threshold'):
            cutoff=int(op[9:]);im=ImageOps.grayscale(im).point(lambda value,cutoff=cutoff:255 if value>=cutoff else 0)
    return im


def run(args):
    sys.path.insert(0,str(args.include_temp))
    from PIL import Image,ImageFilter,ImageOps
    import tkinter as t
    native=args.engine.resolve();td=native.parent/'tessdata'
    if not native.is_file() or native.name.lower()!='tesseract.exe' or not (td/'eng.traineddata').is_file():raise ValueError('actual local native Tesseract with eng data required')
    if args.repeats<5:raise ValueError('at least five repeated OCR measurements desired')
    langs=[x for x in ['eng','rus','osd'] if (td/f'{x}.traineddata').is_file()]
    args.output.mkdir(parents=True,exist_ok=True);r={'schema':'agentview.ocr-root.r0','status':'RUNNING','scope':'Disposable own Tk synthetic controls; no genuine mature app, input, or state changes. Whole-button wide-enough hand-selected ROI. Models/whitelists intentionally tested as diagnostics.','references':{'button':'Save','label':'Export saved. Invoice 2026.'},'environment':{'python':sys.version.split()[0],'pillow':Image.__version__,'native_sha256':sha(native),'traineddata_sha256':{k:sha(td/f'{k}.traineddata') for k in langs},'available_langs':langs,'repeats':args.repeats,'warmups_excluded':args.warmups,'native_psm':'3 unconstrained whole render start only; experimental PSM/whitelist explicitly substrings diagnostic','ms_scope':'CLI Popen+communicate per saved PNG including native open/output; excludes render, capture, PNG/hash/QA, Python/Pillow init, dependency loading/warmup; not action/UI time.','whitelist':'Only tessedit_char_whitelist=Save ASCII tested, not multi-language lexical recovery.'},'gdi_geometry':json.loads((Path(__file__).resolve().parents[1]/'lab/tasks/T-608-evidence/font-metrics.json').read_text(encoding='utf-8')),'renders':[],'results':[],'errors':[]}
    def save():
        f=args.output/'ocr-root-results.json';tmp=f.with_suffix('.json.tmp');tmp.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(tmp,f)
    root=t.Tk();root.withdraw();root.title('AV root OCR own');root.geometry(f'{W}x{H}+32+32');root.resizable(False,False)
    label=t.Label(root,text=r['references']['label'],padx=6,pady=6)
    label.pack(anchor='w',padx=18,pady=(10,5))
    button=t.Button(root,text='Save',padx=7,pady=5,command=lambda:None)
    button.pack(anchor='w',padx=22,pady=(0,9))
    root.update_idletasks();root.deiconify();root.lift();root.update()
    hwnd=root.winfo_id();u=c.WinDLL('user32',use_last_error=True);u.GetDpiForWindow.argtypes=[w.HWND];u.GetDpiForWindow.restype=w.UINT
    # Native Tk scaling uniformly changes measured logical UI rendering. Fixed 16/20/10pt (Segoe UI) test light controls. Extra 2x repeat/dark is explicit.
    configurations=[('native96_segoe20_light',1,1,'Segoe UI',20,'bold',20,'light'),('native192_segoe20_light_repeat',2,1,'Segoe UI',20,'bold',20,'light'),('native144_segoe20_light',1.5,1,'Segoe UI',20,'bold',20,'light'),('native96_segoe10_light',1,1,'Segoe UI',10,'normal',10,'light'),('native192_segoe10_light',2,1,'Segoe UI',10,'normal',10,'light'),('native192_consolas20_light',2,2,'Consolas',20,'normal',20,'light'),('native192_segoe20_dark',2,2,'Segoe UI',20,'bold',20,'dark'),('native96_consolas20_light',1,2,'Consolas',20,'normal',20,'light')]
    # Render each with actual fonts/weights. H=270 fits 2x tall stacked controls for label20 + save20. Dark has explicit contrast.
    render_meta={}
    for index,(tag,scale,fontkind,family,label_size,weight,button_size,theme) in enumerate(configurations):
        scale_float=BASE_SCALING*scale;root.tk.call('tk','scaling',scale_float)
        bg=LIGHT if theme=='light' else DARK;fg='#111827' if theme=='light' else '#f4f6fa';btnbg='#ffffff' if theme=='light' else '#324965';act='#dce8f0' if theme=='light' else '#406080'
        root.configure(bg=bg);label.configure(text=r['references']['label'],font=(family,label_size,weight),bg=bg,fg=fg);button.configure(text='Save',font=(family,button_size),bg=btnbg,fg=fg,activebackground=act,activeforeground=fg)
        for _ in range(5):root.update_idletasks();root.update();time.sleep(.025)
        rgb,cap=copy_owned_client(hwnd,'printwindow',Image);assert rgb is not None and cap.get('returned') and not cap.get('error'),cap
        rgb=rgb.convert('RGB');ex=rgb.getextrema();assert not all(a==b for a,b in ex),'Uniform captured own frame'
        bbox=[button.winfo_rootx()-root.winfo_rootx(),button.winfo_rooty()-root.winfo_rooty(),button.winfo_width(),button.winfo_height()]
        # Fixed complete button rect including padding; for below/outside image invalid crop detected, inspect then correct coordinates before capture not from OCR.
        x,y,bw,bh=bbox;pad=4;rect=(x-pad,y-pad,x+bw+pad,y+bh+pad);assert rect[0]>=0 and rect[1]>=0 and rect[2]<=rgb.width and rect[3]<=rgb.height,(rect,rgb.size)
        full=args.output/f'{tag}-full.png';rgb.save(full,'PNG');wholepath=plain=args.output/f'{tag}-whole-button.png';tile=rgb.crop(rect);tile.save(plain,'PNG')
        info=[root.winfo_rootx(),root.winfo_rooty(),root.winfo_height(),rgb.height]
        info={'tag':tag,'scale':scale,'font_kind':fontkind,'family':family,'theme':theme,'requested_label_font':f'{family} {label_size} {weight}','requested_button_font':f'{family} {button_size}','button_font_startup':fontkind,'actual_label_font':str(label.cget('font')),'actual_button_font':str(button.cget('font')),'button_class':button.winfo_class(),'tk_scaling':scale_float,'dpi':u.GetDpiForWindow(hwnd),'widget_bbox_local':bbox,'ROI_xyxy':rect,'control_capture_size':list(tile.size),'full_png':full.name,'whole_button_png':plain.name,'whole_button_sha256':sha(plain),'full_sha256':sha(full),'extrema':ex,'distinct_rgb':len(rgb.getcolors(maxcolors=rgb.width*rgb.height) or []),'capture':cap,'actual_button_noise_ratio_note':'No formal inversion, char whitelist for baseline next.'}
        # Native uncropped output confirms title/frame versus client capture shape; do not use for most metrics.
        whole=cli(native,plain,'eng',3);info['whole_roi_native']=whole;info['whole_roi_native']['metrics']=observe('Save',whole['raw_stdout'])
        r['renders'].append(info);render_meta[tag]=(tile,rect);save()
    # Fast native rescan on whole control tile 10x: psm13 raw3, PSM6.., versus sources. No crop evidence changed for synthetic truth.
    primaries=[('native96_consolas20_light','native_large'),('native192_segoe20_light_repeat','re_render_segoe_large'),('native144_segoe20_light','re_render1.5x'),('native96_segoe10_light','native_small10'),('native192_segoe10_light','re_render10_2x'),('native192_consolas20_light','native_scaling2_consolas_darkstyle'),('native192_segoe20_dark','re_render_dark'),('native192_segoe20_light_repeat','repeat_save_light')]
    allowed=set(langs);candidates=[]
    jobs=[('raw_primary_lstm_psm7',[], 'eng',1,7,False),('raw_lstm_psm10',[], 'eng',1,10,False),('raw_lstm_psm11',[], 'eng',1,11,False),('raw_lstm_psm13',[], 'eng',1,13,False),('raw_psm6',[], 'eng',1,6,False),('whitelist_psm7',[], 'eng',1,7,True),('whitelist_psm10',[], 'eng',1,10,True),('model_eng_oem0_psm7',[], 'eng',0,7,False),('model_osd_oem1_psm7',[], 'osd',1,7,False),('sharpen_lstm_psm7',['sharp'],'eng',1,7,False),('sharpen_lstm_psm10',['sharp'],'eng',1,10,False),('invert_lstm_psm7',['invert'],'eng',1,7,False),('x4_lanczos_lstm_psm7',['x4'],'eng',1,7,False),('x4_lanczos_lstm_psm10',['x4'],'eng',1,10,False),('x6_lanczos_lstm_psm7',['x6'],'eng',1,7,False),('x6_lanczos_lstm_psm10',['x6'],'eng',1,10,False),('x4_sharp_psm7',['x4','sharp'],'eng',1,7,False),('x6_sharp_psm7',['x6','sharp'],'eng',1,7,False),('gray_th160_psm7',['grayscale','threshold160'],'eng',1,7,False),('gray_th220_psm7',['grayscale','threshold220'],'eng',1,7,False),('x4_sharp_gray_th160_psm7',['x4','sharp','grayscale','threshold160'],'eng',1,7,False),('x6_sharp_gray_th220_psm10',['x6','sharp','grayscale','threshold220'],'eng',1,10,False)]
    # use each source render but duplicate first large light as an independent source run for same config repeated repro evidence. Do not call same run 5 N.
    srcs=['native96_consolas20_light','native192_segoe20_light_repeat','native144_segoe20_light','native96_segoe10_light','native192_segoe10_light','native192_consolas20_light','native192_segoe20_dark']
    for tag in srcs:
        pic,rect=render_meta[tag];raw_path=args.output/(tag+'-whole-button.png')
        for name,ops,lang,oem,psm,wl in jobs:
            if lang not in allowed:continue
            im=variant(Image,ImageFilter,ImageOps,pic,ops);namefile=f'{tag}-{name}.png';rawout=args.output/namefile;im.save(rawout,'PNG');sha0=sha(rawout)
            try:
                record={'render':tag,'case':name,'operations':ops,'reference':'Save','png':namefile,'png_sha256':sha0,'dimensions':[im.width,im.height],'psm':psm,'lang':lang,'oem':oem,'char_whitelist':'Save' if wl else None,'samples':[]}
                # Explicitly only five independent NEW native measurement invocations; retained evidence is not replay from cache.
                for i in range(args.repeats):
                    got=cli(native,rawout,lang,psm,wl,oem);text=got['raw_stdout'];got.update({'repeat':i+1,'metrics':observe('Save',text),'display_view':text.strip(),'bounded_recovered_soft_suffix':False});record['samples'].append(got)
                times=[s['ms'] for s in record['samples']];record['median_ms']=statistics.median(times);record['min_ms']=min(times);record['max_ms']=max(times);record['exact_save_count']=sum(s['raw_stdout'].strip('\r\n')=='Save' for s in record['samples']);record['raw_values']=sorted({s['raw_stdout'] for s in record['samples']});r['results'].append(record);save()
                # Also preserve five calls raw transcripts sum sample count.
            except Exception as ex:
                r['errors'].append({'tag':tag,'case':name,'error':str(ex)[:300]});save()
    r['status']='RECORDED';save();root.destroy();return 0 if not r['errors'] else 1


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--engine',type=Path,required=True);p.add_argument('--include-temp',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--repeats',type=int,default=5);p.add_argument('--warmups',type=int,default=1);return run(p.parse_args(argv))
if __name__=='__main__':raise SystemExit(main())
