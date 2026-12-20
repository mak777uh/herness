"""T-608 actual recreated Tk interpreter per render. Own Win32 Tk controls only; no foreign screen/input/tasks or changes to runtime.

Re-passing tk scaling on existing controls in first probe can leave stale pixel metrics. This driver starts a fresh Python process
with Tcl -scaling=<value> before Tk object instantiation and feeds proof PNG after native window creation to OCR. 
"""
from __future__ import annotations
import argparse,ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import sys,time,os,subprocess,json,statistics,hashlib,traceback,math
sys.path.insert(0,str(Path(__file__).resolve().parent));from av_ocr_ui_probe import copy_owned_client,sha;from av_ocr_metrics import observe
LIGHT='#e9eff5';DARK='#18263b'
CASES=[('native1.0_Segoe20_light',1.0,'Segoe UI',20,'light'),('native2.0_Segoe20_light',2.0,'Segoe UI',20,'light'),('native2.0_Segoe20_light_2nd',2.0,'Segoe UI',20,'light'),('native1.5_Segoe20_light',1.5,'Segoe UI',20,'light'),('native1.0_Consolas20_light',1.0,'Consolas',20,'light'),('native2.0_Consolas20_light',2.0,'Consolas',20,'light'),('native2.0_Segoe20_dark',2.0,'Segoe UI',20,'dark'),('native1.0_Segoe10_light',1.0,'Segoe UI',10,'light'),('native1.5_Segoe10_light',1.5,'Segoe UI',10,'light'),('native2.0_Segoe10_light',2.0,'Segoe UI',10,'light'),('native2.5_Segoe10_light',2.5,'Segoe UI',10,'light')]


def make(scale, family, size, theme, r):
    import tkinter as t
    # Each nested main uses freshly launched Python with initial Tcl scaling; *do not* pass current runtime CUA*.
    sys.argv=['fixture', '.', f'-scaling={scale}']
    r=t.Tk();r.window_identity=id(r);r.withdraw();r.title('AV OCR ROOT own-created');r.geometry('820x390+32+32');r.resizable(False,False)
    bg=LIGHT if theme=='light' else DARK;fg='#111827' if theme=='light' else '#f6f8fc';bgb='#ffffff' if theme=='light' else '#304a66';act='#dce8f0' if theme=='light' else '#416889'
    r.configure(bg=bg)
    lab=t.Label(r,text='Export saved. Invoice 2026.',font=(family,size,'bold' if family=='Segoe UI' else 'normal'),fg=fg,bg=bg,padx=8,pady=8);lab.pack(anchor='w',padx=18,pady=(12,8))
    b=t.Button(r,text='Save',font=(family,size),fg=fg,bg=bgb,activebackground=act,activeforeground=fg,padx=9,pady=7,command=lambda:None);b.pack(anchor='w',padx=22,pady=(0,10))
    for _ in range(8):r.update_idletasks();r.update();time.sleep(.022)
    rect=[b.winfo_rootx()-r.winfo_rootx(),b.winfo_rooty()-r.winfo_rooty(),b.winfo_width(),b.winfo_height()]
    actual=float(r.tk.call('tk','scaling'))
    return r,b,lab,actual,rect


def paint_main(args):
    sys.path.insert(0,str(args.include_temp));from PIL import Image
    r,b,lab,actual,rect=make(args.scale,args.family,args.size,args.theme,None)
    try:
        image,cap=copy_owned_client(r.winfo_id(),'printwindow',Image);assert image is not None and cap.get('returned') and not cap.get('error'),cap
        rgb=image.convert('RGB');assert not all(a==z for a,z in rgb.getextrema()),'Uniform own bitmap'
        x,y,bw,bh=rect;padding=11;box=[max(0,x-padding),max(0,y-padding),min(rgb.width,x+bw+padding),min(rgb.height,y+bh+padding)];fullout=args.image/'full.png';tileout=args.image/'button.png';rgb.save(fullout,'PNG');rgb.crop(box).save(tileout,'PNG')
        # record current font path actual and fontsize. Include bitmap pixel 'ink' extents are not binary true glyph bounds due antialias.
        print('OWN_RENDER='+json.dumps({'tag':args.tag,'tk':str(r.tk.call('info','patchlevel')),'identity':r.window_identity,'scaling_actual':actual,'argv':sys.argv[2:],'dpi':c.windll.user32.GetDpiForWindow(w.HWND(r.winfo_id())),'window_origin':[r.winfo_rootx(),r.winfo_rooty()],'window_size_measured_after':[r.winfo_width(),r.winfo_height()],'button_rect':rect,'roi':box,'size':list(rgb.size),'pixels_hash':sha(fullout),'roi_hash':sha(tileout),'font_request':f'{args.family} {args.size}','label_actual':str(lab.cget('font')),'button_actual':str(b.cget('font')),'capture':cap,'rgb_extrema':rgb.getextrema(),'distinct':len(rgb.getcolors(maxcolors=rgb.width*rgb.height) or [])},ensure_ascii=False),flush=True)
        time.sleep(args.dwell)
    finally:
        try:r.destroy()
        except Exception:pass
    return 0


def run(args):
    sys.path.insert(0,str(args.include_temp));from PIL import Image,ImageFilter,ImageOps
    native=args.engine.resolve();td=native.parent/'tessdata';assert native.is_file() and (td/'eng.traineddata').is_file()
    if args.repeats<5:raise ValueError('repeats at least 5 needed')
    args.output.mkdir(parents=True,exist_ok=True);r={'schema':'agentview.ocr.root.dpi.r0','status':'RUNNING','scope':'Actual freshly initialized Tcl/Tk with -scaling per render. Disposable own Tk window/toolkit only, synthetic sources explicitly given in argv; not production/real DPI monitor changes. Observed glyph pixels differ; files include normal Tk border/antialias.','method':{'fresh_runtime':'new Python/Tk interpreter per render, sys.argv[2:] -scaling before Tk initialization','source_render_process':'same child process captures own HWND via PrintWindow(PW_RENDERFULLCONTENT), writes PNG; parent invokes native OCR only after child exits and hash check','old_cache_note':'T-608 first-single-shot setting tk scaling on existing buttons produced same hash despite readback: retained first results excluded from actual larger-source claims.','psm':'primary unconstrained psm7 diagnostic cropped full own control; raw stdout still newlines counted','ms_scope':'native CLI Popen+communicate per captured/derived PNG excluding capture, read render, resize/encode, QA/hash, Python/Pillow startup and warmup; not UI time','normalization':'none'},'environment':{'python':sys.version.split()[0],'pillow':Image.__version__,'native_sha256':sha(native),'eng_sha256':sha(td/'eng.traineddata'),'osd':(td/'osd.traineddata').is_file(),'native_version':subprocess.run([str(native),'--version'],capture_output=True,timeout=12).stdout.decode('utf8','replace').splitlines()[0].strip(),'repeats':args.repeats,'warmups':args.warmups},'cases':[],'errors':[]}
    def save():
        p=args.output/'fresh-dpi-results.json';tmp=p.with_suffix('.json.tmp');tmp.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(tmp,p)
    for tag,scale,fam,size,theme in CASES:
        work=args.output/tag;work.mkdir(exist_ok=True);row={'tag':tag,'scale':scale,'family':fam,'points':size,'theme':theme,'status':'NOT_MEASURED','jobs':[]};r['cases'].append(row);save()
        command=[sys.executable,'-B',str(Path(__file__).resolve()),'--tag',tag,'--scale',str(scale),'--family',fam,'--size',str(size),'--theme',theme,'--repeats',str(args.repeats),'--warmups',str(args.warmups),'--image',str(work),'--engine',str(native),'--include-temp',str(args.include_temp),'--dwell','.22','--output',str(args.output)]
        p=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=45);line=p.stdout.decode('utf8','replace').strip();assert p.returncode==0 and line.startswith('OWN_RENDER='),('OWN_RENDER_FAILED',tag,p.returncode,line,p.stderr.decode('utf8','replace')[:280]);row['render']=json.loads(line[len('OWN_RENDER='):]);save()
        meta=row['render'];tile=work/'button.png';digest=sha(tile);assert digest==meta['roi_hash'];original=Image.open(tile);original.load();direct=original.convert('RGB')
        # Declared diagnostic variants. The 1.0 x shape is actual small source; direct pixels not altered other than crop.
        variants=[('raw_psm7',[],1,'eng',False),('raw_psm10',[],10,'eng',False),('x4_lanczos_psm7',['x4'],7,'eng',False),('x6_lanczos_psm7',['x6'],7,'eng',False),('sharpen_psm7',['sharp'],7,'eng',False),('invert_psm7',['invert'],7,'eng',False),('lanczos6_sharpen_invert_psm7',['x6','sharp','invert'],7,'eng',False),('native_whitelist_psm7',[],7,'eng',True),('native_whitelist_psm10',[],10,'eng',True),('osd_psm7',[],7,'osd',False),('gray_threshold160_psm7',['gray_threshold160'],7,'eng',False),('gray_threshold200_psm7',['gray_threshold200'],7,'eng',False)]
        if tag=='native1.0_Segoe10_light':variants=[v for v in variants if v[0] not in ('osd_psm7',)].copy()
        grr=[]
        for vn,ops,psm,lang,wl in variants:
            im=direct.copy()
            for op in ops:
                if op=='x4':im=im.resize((im.width*4,im.height*4),Image.Resampling.LANCZOS)
                if op=='x6':im=im.resize((im.width*6,im.height*6),Image.Resampling.LANCZOS)
                if op=='sharp':im=im.filter(ImageFilter.UnsharpMask(radius=1.2,percent=180,threshold=2))
                if op=='invert':im=ImageOps.invert(im)
                if op in ('gray_threshold160','gray_threshold200'):
                    cutoff=int(op[len('gray_threshold'):]);im=ImageOps.grayscale(im).point(lambda value,limit=cutoff:255 if value>=limit else 0)
            path=work/(vn+'.png');im.save(path,'PNG');pic_sha=sha(path);jj={'name':vn,'ops':ops,'ocr_lang':lang,'psm':psm,'whitelist':'Save' if wl else None,'whitelist_type':'ASCII diagnostic, stronger lexical prior not equivalent unconstrained accuracy','oem':1,'size_px':list(im.size),'processed_png':str(path.relative_to(args.output)).replace('\\','/'),'processed_png_sha256':pic_sha,'samples':[]}
            def one():
                assert sha(path)==pic_sha
                start=time.perf_counter_ns()
                commands=[str(native),str(path),'stdout','-l',lang,'--oem','1','--psm',str(psm)]+(['-c','tessedit_char_whitelist=Save'] if wl else [])
                with subprocess.Popen(commands,stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL) as proc:out,err=proc.communicate(timeout=40)
                ms=(time.perf_counter_ns()-start)/1e6;assert not proc.returncode,(tag,vn,err.decode('utf8','replace')[:190]);assert sha(path)==pic_sha
                text=out.decode('utf8','replace');return {'raw_stdout':text,'raw_hex':out.hex(),'ms':ms,'metrics':observe('Save',text),'diagnostic_stderr':err.decode('utf8','replace')}
            try:
                for _ in range(args.warmups):one()
                for i in range(args.repeats):jj['samples'].append({'repeat':i+1,**one()})
                ts=[s['ms'] for s in jj['samples']];jj.update({'median_ms':statistics.median(ts),'min_ms':min(ts),'max_ms':max(ts),'raw_values':sorted({s['raw_stdout'] for s in jj['samples']}),'display_values':sorted({s['raw_stdout'].strip() for s in jj['samples']}),'exact_save_count_strip_newlines_only':sum(s['raw_stdout'].strip('\r\n')=='Save' for s in jj['samples'])})
            except Exception as ex:jj['error']=str(ex)[:220];r['errors'].append({'tag':tag,'name':vn,'detail':jj['error']});save()
            row['jobs'].append(jj);save()
        row['status']='MEASURED_OWN_NATIVE_RENDER';save()
    r['status']='RECORDED_FRESH_SCALE';save();return 0 if not r['errors'] else 2


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--tag');ap.add_argument('--scale',type=float);ap.add_argument('--family');ap.add_argument('--size',type=int);ap.add_argument('--theme');ap.add_argument('--dwell',type=float,default=.22);ap.add_argument('--image',type=Path);ap.add_argument('--engine',type=Path);ap.add_argument('--include-temp',type=Path);ap.add_argument('--output',type=Path);ap.add_argument('--repeats',type=int,default=5);ap.add_argument('--warmups',type=int,default=0);ap.add_argument('--paint',action='store_true');a=ap.parse_args(argv)
    # Reject discovery mode: historical driver cannot safely create its own children without an explicit --child command.
    raise ValueError('T-608 invalidated helper; use tools/av_ocr_root_minimal.py or tools/av_ocr_root.py, not this launcher')
if __name__=='__main__':raise SystemExit(main())
