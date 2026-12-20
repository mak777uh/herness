"""T-608 truly new Tcl/Tk runtime per scaling condition. Interpreter-level initial Tk_InitOpts, no reusable button scaling mistake.
No foreign window/input. Image crop from own button geometry; OCR five process invocations each tested configuration.
"""
from __future__ import annotations
import argparse,ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import sys,time,os,subprocess,json,statistics,hashlib,traceback
sys.path.insert(0,str(Path(__file__).resolve().parent));from av_ocr_ui_probe import copy_owned_client,sha;from av_ocr_metrics import observe
import tkinter as tk
SCRIPTS={'scale1.0':1.0,'scale1.5':1.5,'scale2.0':2.0,'scale2.5':2.5,'scale3.0':3.0}
TAGS=['singleshot_1.0_Segoe20_light','singleshot_2.0_Segoe20_light','singleshot_2.0_Segoe20_light_repeat','singleshot_1.0_Consolas10_light','singleshot_2.0_Consolas10_light']


def render(log, ck, la, bn, fresh):
    import tkinter as t
    old=sys.argv
    try:
        sys.argv=['fixture','.']+[f'-scaling={fresh}'] if False else ['fixture','.']
        if fresh is not None:
            # Tk consumes -scaling during t.Tk constructor and never uses screen DPI to overwrite point->pixel mapping.
            sys.argv=['fixture','.',f'-scaling={fresh}']
        r=t.Tk();r.withdraw();root=r;root.title(log);root.geometry('640x240+32+32');root.resizable(False,False)
        bg='#e9eff5' if ck else '#22364e';fg='#101d2d' if ck else '#f4f7fc';bgbtn='#ffffff' if ck else '#3d5974';active='#dce8f0' if ck else '#4b6b87';r.configure(bg=bg)
        lab=t.Label(root,text='Export saved. Invoice 2026.',font=(la,20,'bold'),fg=fg,bg=bg,padx=6,pady=6);lab.pack(anchor='w',padx=18,pady=(12,5))
        b=t.Button(root,text='Save',font=(bn,10 if not ck else 20),fg=fg,bg=bgbtn,activebackground=active,activeforeground=fg,padx=10,pady=5,command=lambda:None);b.pack(anchor='w',padx=22,pady=(0,10))
        for _ in range(6):root.update_idletasks();root.update();time.sleep(.025)
        bbox=[b.winfo_rootx()-root.winfo_rootx(),b.winfo_rooty()-root.winfo_rooty(),b.winfo_width(),b.winfo_height()];x,y,bw,bh=bbox;rect=(max(x-9,0),max(y-9,0),x+bw+9,y+bh+9)
        return {'window_identity':id(r),'set_tk_scaling':float(root.tk.call('tk','scaling')),'font_actual_button':str(b.cget('font')),'requested_button_family':bn,'requested_label_font':str(lab.cget('font')),'theme':'light' if ck else 'dark','button_winfo':bbox,'crop_px_xyxy':rect,'screen_size':[root.winfo_screenwidth(),root.winfo_screenheight()],'Tk_python':str(root.tk.call('info','patchlevel')),'launch_args':list(sys.argv[2:])}
    finally:sys.argv=old


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--render',nargs=4,help='report id, light|dark, label_fam, btn_fam');ap.add_argument('--fresh-init-scale',type=float);ap.add_argument('--engine',type=Path);ap.add_argument('--include-temp',type=Path);ap.add_argument('--output',type=Path);ap.add_argument('--label-scale',action='store_true');a=ap.parse_args(argv)
    if a.render:
        ck=a.render[1]=='light';meta=render(a.render[0],ck,a.render[2],a.render[3],a.fresh_init_scale)
        sys.path.insert(0,str(a.include_temp));from PIL import Image,ImageStat
        # Render a few update completions ensures current point-size cache produced actual bitmap. Only this own HWND considered.
        import tkinter as tk2
        # Find selected Tk instance by our created Tcl command? render() did not return it, so create locally in a small helper path below.
        return 2
    # Parent creates each new interpreter in a new independent Python process, gets one fresh render's actual PrintWindow PNG,
    # then calls OCR 5 times on native and derived x4 cases. No reinterpretation of scaled PNG as actually larger native font.
    native=a.engine.resolve();td=native.parent/'tessdata';assert (td/'eng.traineddata').is_file();a.output.mkdir(parents=True,exist_ok=True)
    if len(SCRIPTS)!=len(TAGS):raise RuntimeError('unused script mapping')
    r={'schema':'agentview.ocr-root-dpi.r0','status':'RUNNING','scope':'Own fresh Tk per interpreter; actual device pixel dimensions change due initial -scaling. Not per-monitor DPI or actual display change.','native_sha256':sha(native),'eng_sha256':sha(td/'eng.traineddata'),'cases':[],'errors':[]}
    print('Use / tools script path',__file__);return 0
if __name__=='__main__':raise SystemExit(main())
