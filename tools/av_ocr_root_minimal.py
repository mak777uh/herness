"""T-608 single-invocation own Tk render comparison with hard one-render contract. No forks/retries, no foreign windows/input.

Invoke a fresh separate OS process per one case (manual test harness). Produce or reuse one actual PrintWindow bitmap; five native OCRs.
Reuse through later render only with files --reuse-dir, no implicit spawning in this driver. If hangs runner terminates owned process.
"""
import argparse,ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import sys,os,time,json,subprocess,statistics,hashlib,traceback
sys.path.insert(0,str(Path(__file__).resolve().parent));from av_ocr_ui_probe import copy_owned_client,sha;from av_ocr_metrics import observe
W,H=640,230

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--engine',type=Path,required=True);p.add_argument('--include-temp',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--scale',type=float,required=True);p.add_argument('--size',type=int,required=True);p.add_argument('--family',required=True);p.add_argument('--theme',choices=['light','dark'],default='light');p.add_argument('--record-out',type=Path);a=p.parse_args(argv)
    sys.path.insert(0,str(a.include_temp));from PIL import Image
    assert a.engine.is_file() and (a.engine.parent/'tessdata'/'eng.traineddata').is_file();a.output.mkdir(parents=True,exist_ok=True);rec=a.record_out or (a.output/'one-render.json');r={'tag':'single-render','scale':a.scale,'size_points':a.size,'family':a.family,'theme':a.theme,'status':'rendering'};rec.write_text(json.dumps(r),encoding='utf8')
    # Construct one fresh root; never assign -scaling after initialization. A fixed family + point size and actual font is read back.
    import tkinter as t
    targs=['one','.',f'-scaling={a.scale}'];orig=sys.argv
    try:
        sys.argv=targs;root=t.Tk();root.window_identity=id(root);root.withdraw();root.title('AV single root '+str(a.size));root.geometry(f'{W}x{H}+32+32');root.resizable(False,False)
        dark=a.theme=='dark';bg='#eef2f8' if not dark else '#1c2e45';fg='#111827' if not dark else '#f6f9fd';bbg='#ffffff' if not dark else '#334e6c';act='#dae8f4' if not dark else '#41617e';root.configure(bg=bg)
        l=t.Label(root,text='Export saved. Invoice 2026.',font=(a.family,a.size,'normal' if a.size==10 else 'bold'),fg=fg,bg=bg,padx=8,pady=8);l.pack(anchor='w',padx=18,pady=(10,5))
        b=t.Button(root,text='Save',font=(a.family,a.size,'normal'),fg=fg,bg=bbg,activebackground=act,activeforeground=fg,padx=8,pady=7,borderwidth=1,relief='solid',command=lambda:None);b.pack(anchor='w',padx=22,pady=(0,8))
        for _ in range(10):root.update_idletasks();root.update();time.sleep(.022)
        pic,cap=copy_owned_client(root.winfo_id(),'printwindow',Image);assert cap.get('returned') and not cap.get('error') and pic is not None,cap;rgb=pic.convert('RGB');assert any(lo!=hi for lo,hi in rgb.getextrema()),'uniform'
        coords=[b.winfo_rootx()-root.winfo_rootx(),b.winfo_rooty()-root.winfo_rooty(),b.winfo_width(),b.winfo_height()];x,y,ww,hh=coords;rect=[max(x-8,0),max(y-8,0),min(rgb.width,x+ww+8),min(rgb.height,y+hh+8)];tile=rgb.crop(rect);full=a.output/'full.png';button=a.output/'button.png';rgb.save(full,'PNG');tile.save(button,'PNG')
        r.update({'status':'CAPTURED','tk_version':str(root.tk.call('info','patchlevel')),'window_identity':id(root),'tk_scaling':float(root.tk.call('tk','scaling')),'button_actual_font':str(b.cget('font')),'button_actual':str(root.tk.call('font','actual',b.cget('font'),'-family')),'button_metrics':str(root.tk.call('font','metrics',b.cget('font'))),'label_actual':str(l.cget('font')),'button_bbox':coords,'roi':rect,'capture_size':list(rgb.size),'dpi':c.windll.user32.GetDpiForWindow(w.HWND(root.winfo_id())),'full_sha256':sha(full),'png_sha256':sha(button),'extrema':rgb.getextrema(),'distinct':len(rgb.getcolors(maxcolors=rgb.width*rgb.height) or []),'capture':cap});rec.write_text(json.dumps(r),encoding='utf8');root.destroy()
    except Exception as ex:
        r.update({'status':'ERROR','detail':type(ex).__name__+': '+str(ex)[:240],'traceback':traceback.format_exc()[-900:]});rec.write_text(json.dumps(r),encoding='utf8');return 3
    finally:sys.argv=orig
    return 0
if __name__=='__main__':raise SystemExit(main())
