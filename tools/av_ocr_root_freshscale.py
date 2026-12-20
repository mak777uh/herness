"""T-608 follow-up: fresh native Tk interpreter per scale, actual pixel extents; no reused old font-size cache. Own window only."""
from __future__ import annotations
import argparse,ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import sys,time,os,subprocess,json,statistics,hashlib,traceback
sys.path.insert(0,str(Path(__file__).resolve().parent));from av_ocr_ui_probe import copy_owned_client,sha;from av_ocr_metrics import observe
W,H=600,180
# Starting direct fresh interpreter scalings. Tk computes logical font sizes at interpreter init; do not change after creating a Toplevel.
CASES=[(.96,'scaled096_10pt_dark',True,'Consolas'),(1.3333333333333333,'scaled133_10pt_light',False,'Consolas'),(2,'scaled200_10pt_light',False,'Consolas'),(2.6666666666666665,'scaled267_10pt_dark',False,'Consolas'),(2,'scaled200_20pt_light',False,'Segoe UI'),(2,'scaled200_20pt_light_fresh_repeat',False,'Segoe UI')]


def run(args):
    sys.path.insert(0,str(args.include_temp));from PIL import Image,ImageFilter,ImageOps
    import tkinter as t
    native=args.engine.resolve();td=native.parent/'tessdata';assert (td/'eng.traineddata').is_file()
    if args.repeats<5:raise ValueError('needs five measured repeats per rule')
    args.output.mkdir(parents=True,exist_ok=True)
    r={'schema':'agentview.ocr-root-freshscale.r0','status':'RUNNING','scope':'Own freshly instantiated Tk interpreter per scaling condition; no external screen/input. Single controlled background, lighting optimized diagnostic. Not real app acceptance.','native_sha256':sha(native),'eng_sha256':sha(td/'eng.traineddata'),'font_files':{'segoe':sha(Path('C:/Windows/Fonts/segoeui.ttf')),'consolas':sha(Path('C:/Windows/Fonts/consola.ttf'))},'cases':[],'errors':[]}
    def save():
        out=args.output/'fresh-scale-results.json';tmp=out.with_suffix('.json.tmp');tmp.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8');os.replace(tmp,out)
    for scale,tag,dark,family in CASES:
        row={'tag':tag,'scale':str(scale),'family':family,'is_dark':dark,'reference':'Save','samples':[]};r['cases'].append(row);save()
        tcl=t.Tcl();tcl.call('load',str(Path(t.__file__).resolve().parent/'_tkinter.pyd').replace('_tkinter.pyd','tcl8.6'/'tk8.6'/'tk86t.dll').replace('/.','/')) if False else None
        tcl.call('load','C:/Users/Admin/AppData/Local/Programs/Python/Python313/DLLs/tcl86t.dll');tcl.call('load','C:/Users/Admin/AppData/Local/Programs/Python/Python313/DLLs/tk86t.dll');tcl.eval('tk scaling '+str(scale));root=t.Toplevel(tcl);root.withdraw();root.title('AV own button scale root');root.geometry(f'{W}x{H}+32+32');root.resizable(False,False)
        try:
            bg='#23364d' if dark else '#e9eff5';fg='#f4f7fc' if dark else '#101d2d';buttonbg='#365775' if dark else '#ffffff';active='#557897' if dark else '#dce8f0'
            root.configure(bg=bg)
            t.Label(root,text='Save',font=(family,10 if '10pt' in tag else 20,'normal' if '10pt' in tag else 'bold'),bg=bg,fg=fg,padx=6,pady=6).pack(anchor='w',padx=18,pady=(8,4)) # The label intentionally same control word, allow whole-client recognition; crop target only own actual button below.
            btn=t.Button(root,text='Save',font=(family,10 if '10pt' in tag else 20),fg=fg,bg=buttonbg,activebackground=active,activeforeground=fg,padx=10,pady=5,command=lambda:None);btn.pack(anchor='w',padx=22,pady=(0,8))
            for _ in range(7):root.update_idletasks();root.update();time.sleep(.02)
            img,raw=copy_owned_client(root.winfo_id(),'printwindow',Image);assert img is not None and raw.get('returned') and not raw.get('error'),raw
            rgb=img.convert('RGB');assert not all(a==b for a,b in rgb.getextrema()),'Uniform captured frame'
            bbox=[btn.winfo_rootx()-root.winfo_rootx(),btn.winfo_rooty()-root.winfo_rooty(),btn.winfo_width(),btn.winfo_height()];x,y,bw,bh=bbox
            rect=(max(0,x-10),max(0,y-8),min(rgb.width,x+bw+10),min(rgb.height,y+bh+8));tile=rgb.crop(rect);p=args.output/f'{tag}-native-button.png';rgb.save(args.output/f'{tag}-full.png','PNG');tile.save(p,'PNG');
            row.update({'scaling_readback':str(tcl.call('tk','scaling')),'window_xy':[root.winfo_rootx(),root.winfo_rooty()],'button_rect':bbox,'roi':list(rect),'capture_size':list(rgb.size),'extrema':rgb.getextrema(),'distinct_colors':len(rgb.getcolors(maxcolors=rgb.width*rgb.height) or []),'button_bbox_font':str(btn.cget('font')),'button_requested_family':family,'button_requested_size_points':10 if '10pt' in tag else 20,'png':p.name,'png_sha256':sha(p)})
            r['gdi_quote']='GDI metrics of same local family separately measured; pixel dark span within button not assumed a font px size.' if not r.get('gdi_quote') else r.get('gdi_quote')
            cases=[('raw_native_lstm_psm7',[], 'eng',1,7,False),('raw_native_lstm_psm10',[], 'eng',1,10,False),('x4_lanczos_lstm_psm7',['x4'], 'eng',1,7,False),('x6_lanczos_lstm_psm7',['x6'], 'eng',1,7,False),('sharpen_lstm_psm7',['sharp'], 'eng',1,7,False),('invert_lstm_psm7',['invert'], 'eng',1,7,False),('gray_th160_psm7',['gray_th160'], 'eng',1,7,False),('whitelist_lstm_psm7',[], 'eng',1,7,True),('osd_psm7',[], 'osd',1,7,False)]
            if not dark:
                for cname,ops,lang,oem,psm,wl in cases:
                    variants=[];data=tile.convert('RGB')
                    for op in ops:
                        if op=='x4':data=data.resize((data.width*4,data.height*4),Image.Resampling.LANCZOS)
                        if op=='x6':data=data.resize((data.width*6,data.height*6),Image.Resampling.LANCZOS)
                        if op=='sharp':data=data.filter(ImageFilter.UnsharpMask(radius=1.1,percent=160,threshold=2))
                        if op=='invert':data=ImageOps.invert(data)
                        if op=='gray_th160':data=ImageOps.grayscale(data).point(lambda v:255 if v>=160 else 0)
                    q=args.output/f'{tag}-{cname}.png';data.save(q,'PNG');digest=sha(q);rec={'case':cname,'ops':ops,'file':q.name,'sha256':digest,'size':list(data.size),'samples':[]};row.setdefault('ocr',[]).append(rec)
                    for k in range(args.repeats):
                        begin=time.perf_counter_ns();argsnative=[str(native),str(q),'stdout','-l',lang,'--oem',str(oem),'--psm',str(psm)]+(['-c','tessedit_char_whitelist=Save'] if wl else [])
                        with subprocess.Popen(argsnative,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc:out,err=proc.communicate(timeout=35)
                        ms=(time.perf_counter_ns()-begin)/1e6
                        if proc.returncode:raise RuntimeError(err.decode('utf8','replace')[:200])
                        txt=out.decode('utf8','replace');obs=observe('Save',txt);rec['samples'].append({'repeat':k+1,'ms':ms,'stdout':txt,'metrics':obs});assert sha(q)==digest
                    times=[s['ms'] for s in rec['samples']];rec.update({'median_ms':statistics.median(times),'min_ms':min(times),'max_ms':max(times),'repeat5_exact_without_newlines':all(s['stdout'].strip('\r\n')=='Save' for s in rec['samples']),'unique_raw':sorted({s['stdout'] for s in rec['samples']})});save()
        except Exception as ex:
            row['status']='ERROR';row['detail']=type(ex).__name__+': '+str(ex)[:200];row['traceback']=traceback.format_exc()[-900:];r['errors'].append({'tag':tag,'detail':row['detail']});save()
        finally:
            try:root.destroy()
            except Exception:pass
    r['status']='RECORDED_FRESH_NATIVE_SCALE';save();return 0


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--engine',type=Path,required=True);p.add_argument('--include-temp',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--repeats',type=int,default=5);return run(p.parse_args(argv))
if __name__=='__main__':raise SystemExit(main())
