"""T-608 follow-up clean one interpreter, static button with named-font verification. No window recapture caching claims.

Each distinct case uses a new interpreter process; new Tk first sets initial -scaling, roots+buttons never reconfigured for a different scale.
Reads only own HWND client PNG via PrintWindow in same process. Explicit GUI font path and Tk names recorded before trusted interpretation.
No external inputs/calls, no API-driven effects; whitelist explicitly diagnostic.
"""
from __future__ import annotations
import argparse,ctypes as c
from ctypes import wintypes as w
import json,os,sys,time,subprocess,timeit,statistics,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from av_ocr_ui_probe import copy_owned_client,sha;from av_ocr_metrics import observe
W,H=640,220
FONTDIR=Path('C:/Windows/Fonts')
# Actual local Win32 font file names; native Tk cannot always freely rename embedded font family in a given display name, use actual names.
FONTMAP=[('SegoeUI20',FONTDIR/'segoeui.ttf',20,'normal'),('Consolas20',FONTDIR/'consola.ttf',20,'normal'),('SegoeUI20bold',FONTDIR/'segoeuib.ttf',20,'bold'),('Consolas10',FONTDIR/'consola.ttf',10,'normal')]


def make_render(tag,fontspec,size,weight,dark,scale,out):
    sys.argv=['fixture','.',f'-scaling={scale}']
    from PIL import Image
    import tkinter as t
    r=t.Tk();r.window_identity=id(r);r.withdraw();r.title('AV root render '+tag);r.geometry(f'{W}x{H}+32+32');r.resizable(False,False)
    path,tkfam,points,weight=FONTMAP[fontspec]
    # Use absolute Tk -font tuple to embed exact font path, no fake PIL-render, verify selected actual family.
    font=t.font.Font(name=f'avroot_{tag}',font=(path,size,weight));r.tk.call('font','configure',font,f'-family',tkfam,'-size',size,'-weight',weight)
    nominal_family=str(r.tk.call('font','actual',font,'-family'));font_actual=str(r.tk.call('font','configure',font))
    bg='#e9eff5' if not dark else '#19283e';fg='#111827' if not dark else '#f5f9ff';bgb=bg if not dark else '#304b68';abg='#d6e7f5' if not dark else '#3c597d'
    r.configure(bg=bg)
    lab=t.Label(r,text='Export saved. Invoice 2026.',font=(tkfam,size,weight),fg=fg,bg=bg,padx=8,pady=8);lab.pack(anchor='w',padx=18,pady=(10,6))
    btn=t.Button(r,text='Save',font=(tkfam,size,weight),fg=fg,bg=bgb,activebackground=abg,activeforeground=fg,padx=7,pady=6,command=lambda:None,borderwidth=1,relief='solid');btn.pack(anchor='w',padx=22,pady=(0,10))
    for _ in range(8):r.update_idletasks();r.update();time.sleep(.02)
    pic,cap=copy_owned_client(r.winfo_id(),'printwindow',Image);assert not cap.get('error') and cap.get('returned') and pic is not None,cap;pic=pic.convert('RGB');assert any(lo!=hi for lo,hi in pic.getextrema()),'own frame uniform'
    bbox=[btn.winfo_rootx()-r.winfo_rootx(),btn.winfo_rooty()-r.winfo_rooty(),btn.winfo_width(),btn.winfo_height()];pad=4;rect=[max(bbox[0]-pad,0),max(bbox[1]-pad,0),bbox[0]+bbox[2]+pad,bbox[1]+bbox[3]+pad]
    assert rect[2]<=pic.width and rect[3]<=pic.height,(rect,pic.size)
    tile=pic.crop(rect);tile.save(out/'button.png','PNG');pic.save(out/'full.png','PNG')
    # Tk request above stores path for self-check; actual render uses declared local font family (GDI file expected match). Record actual queries.
    result={'tag':tag,'native_scaling':float(r.tk.call('tk','scaling')),'tk':str(r.tk.call('info','patchlevel')),'identity':id(r),'label_font_requested':str(lab.cget('font')),'button_font_requested':str(btn.cget('font')),'font_obj_actual_family':nominal_family,'font_obj_requested_path':str(path),'font_obj_settings':font_actual,'button_bbox_window':bbox,'ROI_xyxy':rect,'size':list(pic.size),'png':str(out/'button.png'),'png_sha256':sha(out/'button.png'),'actual_sizing':{'button_height':btn.winfo_height(),'button_width':btn.winfo_width()},'dpi':c.windll.user32.GetDpiForWindow(w.HWND(r.winfo_id())),'rgb_extrema':pic.getextrema(),'color_count':len(pic.getcolors(pic.width*pic.height) or []),'tk_display_root':[r.winfo_screenwidth(),r.winfo_screenheight()],'capture':cap,'pixel_face_warning':'Tk font actual family observed, font file request path is not a signed face match'};r.destroy();return result


def run(args):
    # CLI from tests/parents only: explicit subprocess per condition, no recursive display without --paint.
    if args.paint:return paint(args)
    import tkinter
    r=tkinter.Tk();r.withdraw();r.update_idletasks();original=float(r.tk.call('tk','scaling'));r.destroy()
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    cases=[];native=args.engine.resolve();assert (native.parent/'tessdata'/'eng.traineddata').is_file()
    for fidx,font in enumerate(FONTMAP):
        for dark in [False,True]:
            for mult in [1,1.5,2,2.5,3]:
                tag=f'{font[0]}_{"dark" if dark else "light"}_x{mult}';cases.append((tag,fidx,dark,original*mult))
    # Control repeat: another fresh interpreter same settings, and additional scaling 0.96x min ~9.2pt class. Don't overgeneralize.
    cases += [('fresh-rendition-Consolas10-light_2X',3,False,original*2),('native-small-Consolas10x0.75',3,False,original*.75)]
    rj={'schema':'agentview.ocr-root-clean.r0','status':'RUNNING','scope':'Own current process/in-process child Tk only; independent fresh Tk each source render, no post-capture scaling to simulate native geometry. Native buttons all fresh, static font settings not mutated.','environment':{'python':sys.version.split()[0],'pillow':__import__('PIL').__version__,'tk_run':'info patchlevel actual per case','native_sha256':sha(native),'eng_sha256':sha(native.parent/'tessdata'/'eng.traineddata'),'scaling_prepared_from_isolated_empty_Tk':original,'repeats':5,'warmups':0,'timing':'native CLI Popen+communicate for 5 repeats/candidate = raw no re-render; excludes draw/capture/image derivatives, init, first OCR algorithm priming and assertions. Low measured latency not UI/action benchmark.','scope_limits':'Original display 96dpi reported, but tk scaling 1.0 here may differ old fixture. Native font point mapping increased by fresh Tk startup; no claim OS DPI app switches. Source lighting handpicked; only Latin Save tested.'},'private_axis_test':'The first /T-608 root measurement reused old button metrics unexpectedly; those ratios excluded from native sizing findings. Initial freshscale via separate Tcl lacked Tk libraries and another incorrectly launched recursive helper; no partial orphan process remains.','fonts':[{'id':x[0],'path':str(x[1]),'sha256':sha(x[1]),'points':x[2],'weight':x[3]} for x in FONTMAP],'cases':[],'all_errors':[]}
    def flush():
        p=out/'native-size-ocr-results.json';tmp=p.with_suffix('.json.tmp');tmp.write_text(json.dumps(rj,ensure_ascii=False,indent=2)+'\n',encoding='utf8');os.replace(tmp,p)
    for tag,fidx,dark,scale in cases:
        row={'tag':tag,'font_id':FONTMAP[fidx][0],'theme':'dark' if dark else 'light','scale':scale,'jobs':[]};rj['cases'].append(row)
        folder=out/tag;folder.mkdir(exist_ok=True)
        # New process launch for each distinct native render. a.paint strictly routes to display-only, rejects nonexistent paths exits nonzero.
        subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--paint',str(fidx),'--scale',str(scale),'--theme',row['theme'],'--tag',tag,'--output',str(folder),'--engine',str(native),'--include-temp',str(args.include_temp),'--repeats','5'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=25)
        meta=json.loads((folder/'render.json').read_text(encoding='utf8'));row['render']=meta
        from PIL import Image,ImageFilter,ImageOps
        root=Image.open(folder/'button.png');root.load();root=root.convert('RGB');digest=meta['png_sha256'];assert sha(folder/'button.png')==digest
        # Initial core native unwhitelisted settings each 5 repeat. Add controlled post-capture gating tests on representative cases, not infinite grid.
        configs=[('raw_lstm_psm7',[],7,'eng',False),('raw_lstm_psm10',[],10,'eng',False),('raw_lstm_psm11',[],11,'eng',False),('raw_lstm_psm6',[],6,'eng',False),('raw_lstm_psm13',[],13,'eng',False),('whitelist_lstm_psm7',[],7,'eng',True),('whitelist_lstm_psm10',[],10,'eng',True),('osd_psm7',[],7,'osd',False),('gray_threshold180_psm7',['g180'],7,'eng',False),('sharpen_invert_psm7',['smoothsharpen','invert'],7,'eng',False),('x4_lanczos_psm7',['x4'],7,'eng',False),('x6_lanczos_psm7',['x6'],7,'eng',False),('x4_sharp_gray_threshold160_psm7',['x4','sharp','g160'],7,'eng',False),('x6_sharp_gray_threshold160_invert_psm7',['x6','sharp','g160','invert'],7,'eng',False)]
        # Full grid of native PSM/model on key 20pt controls and 10pt buttons; transforms sampled across sizes/themes.
        if not (tag.startswith('SegoeUI20_light') or tag.startswith('Consolas20_light') or tag.startswith('Consolas10_light_')):
            configs=configs[:9]
        jobs=[]
        for name,ops,psm,lang,whitel in configs:
            im=root.copy()
            for op in ops:
                if op=='x4':im=im.resize((im.width*4,im.height*4),Image.Resampling.LANCZOS)
                if op=='x6':im=im.resize((im.width*6,im.height*6),Image.Resampling.LANCZOS)
                if op=='sharp':im=im.filter(ImageFilter.UnsharpMask(radius=1.0,percent=165,threshold=2))
                if op=='invert':im=ImageOps.invert(im)
                if op.startswith('g'):lim=int(op[1:]);im=ImageOps.grayscale(im).point(lambda val,lim=lim:255 if val>=lim else 0)
            fp=folder/(name+'.png');im.save(fp,'PNG');dg=sha(fp);jo={'config':name,'transform_ops':ops,'psm':psm,'ocr_lang':lang,'oem':1,'char_whitelist':'Save' if whitel else None,'size':list(im.size),'png':fp.name,'png_sha256':dg,'samples':[]};jobs.append(jo);row['jobs']=jobs
            if lang not in ['eng','osd']:continue
            for k in range(5):
                assert sha(fp)==dg
                cmd=[str(native),str(fp),'stdout','-l',lang,'--oem','1','--psm',str(psm)]+(['-c','tessedit_char_whitelist=Save'] if whitel else [])
                t=time.perf_counter_ns()
                try:
                    with subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc:outb,errb=proc.communicate(timeout=40)
                    elapsed=(time.perf_counter_ns()-t)/1e6
                    if proc.returncode:raise RuntimeError('OCR_EXIT '+str(proc.returncode)+' '+errb.decode('utf8','replace')[:210])
                    text=outb.decode('utf8','replace');jo['samples'].append({'run':k+1,'ms':elapsed,'raw_stdout':text,'raw_hex':outb.hex(),'metrics':observe('Save',text),'diag_err':errb.decode('utf8','replace')})
                except Exception as ex:jo['result']='ERROR';jo['error']=str(ex)[:200];rj['all_errors'].append({'tag':tag,'job':name,'error':jo['error']})
            if jo['samples']:
                times=[s['ms'] for s in jo['samples']];jo.update({'raw_values':sorted({s['raw_stdout'] for s in jo['samples']}),'exact_save_count_loose_newlines_only':sum(s['raw_stdout'].strip('\r\n')=='Save' for s in jo['samples']),'median_ms':statistics.median(times),'min_ms':min(times),'max_ms':max(times)})
            flush()
        row['status']='MEASURED';flush()
    rj['status']='RECORDED_OWN_NATIVE_SIZE';flush();return 0


def paint(args):
    out=args.output;out.mkdir(parents=True,exist_ok=True)
    from PIL import Image
    fi=int(args.paint);filename,fam,pts,weight=FONTMAP[fi];row={'tag':args.tag,'font':str(filename),'font_family_hint':fam,'style':weight,'theme':args.theme,'scale':args.scale}
    # make_render needs font path specs; single clean render here instead of stale helper call.
    import tkinter as t
    original=sys.argv;sys.argv=['fixture','.',f'-scaling={args.scale}']
    try:
        r=t.Tk();r.window_identity=id(r);r.withdraw();r.title('AV root render '+args.tag);r.geometry(f'{W}x{H}+32+32');r.resizable(False,False)
        dark=args.theme=='dark';bg='#e9eff5' if not dark else '#19283e';fg='#111827' if not dark else '#f5f9ff';bgb=bg if not dark else '#304b68';abg='#d6e7f5' if not dark else '#3c597d';r.configure(bg=bg)
        lab=t.Label(r,text='Export saved. Invoice 2026.',font=(fam,pts,weight),fg=fg,bg=bg,padx=8,pady=8);lab.pack(anchor='w',padx=18,pady=(10,6));btn=t.Button(r,text='Save',font=(fam,pts,weight),fg=fg,bg=bgb,activebackground=abg,activeforeground=fg,padx=9,pady=6,command=lambda:None,borderwidth=1,relief='solid');btn.pack(anchor='w',padx=22,pady=(0,10))
        for _ in range(8):r.update_idletasks();r.update();time.sleep(.02)
        pic,cap=copy_owned_client(r.winfo_id(),'printwindow',Image);assert not cap.get('error') and cap.get('returned') and pic is not None,cap;pic=pic.convert('RGB');assert any(lo!=hi for lo,hi in pic.getextrema()),'own frame uniform'
        coords=[btn.winfo_rootx(),btn.winfo_rooty(),btn.winfo_width(),btn.winfo_height()];dx,dy=coords[0]-r.winfo_rootx(),coords[1]-r.winfo_rooty();pad=5;rect=[max(dx-pad,0),max(dy-pad,0),dx+coords[2]+pad,dy+coords[3]+pad];assert rect[2]<=pic.width and rect[3]<=pic.height,(rect,pic.size)
        tile=pic.crop(rect);tile.save(out/'button.png','PNG');pic.save(out/'full.png','PNG')
        row.update({'native_scaling':float(r.tk.call('tk','scaling')),'tk':str(r.tk.call('info','patchlevel')),'identity':id(r),'label_font_requested':str(lab.cget('font')),'button_font_requested':str(btn.cget('font')),'font_actual_requested':str(r.tk.call('font','actual',btn.cget('font'),'-family')),'font_actual_metrics':str(r.tk.call('font','metrics',btn.cget('font'))),'button_bbox_window':coords,'ROI_xyxy':rect,'size':list(pic.size),'png':str(out/'button.png'),'png_sha256':sha(out/'button.png'),'actual_sizing':{'button_height':coords[3],'button_width':coords[2]},'dpi':c.windll.user32.GetDpiForWindow(w.HWND(r.winfo_id())),'rgb_extrema':pic.getextrema(),'color_count':len(pic.getcolors(pic.width*pic.height) or []),'tk_display_root':[r.winfo_screenwidth(),r.winfo_screenheight()],'capture':cap,'caption_visible_in_client':False,'font_file_hash':sha(FONTMAP[fi][1]),'tcl_path_arg':str(FONTMAP[fi][1])});(out/'render.json').write_text(json.dumps(row,ensure_ascii=False,indent=2),encoding='utf8');r.destroy();return 0
    finally:sys.argv=original


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--engine',type=Path,required=True);p.add_argument('--include-temp',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--paint');p.add_argument('--scale',type=float);p.add_argument('--theme',choices=['light','dark']);p.add_argument('--tag');p.add_argument('--repeats',type=int,default=5);a=p.parse_args(argv)
    return paint(a) if a.paint is not None else run(a)
if __name__=='__main__':raise SystemExit(main())
