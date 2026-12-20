"""T-600 real OCR of disposable own Tk client pixels. No external App capture, desktop input, runtime or network.

Explicit --engine: temp tesseract.exe and sibling tessdata. Explicit --include-temp: Pillow. Writes PNGs + real stdout JSON.
Only fixed own-window client rectangle is captured. Raw vs inline view are distinct scoring views, not changed OCR output.
"""
from __future__ import annotations
import argparse
import ctypes as c
from ctypes import wintypes as w
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time
import traceback
sys.path.insert(0,str(Path(__file__).resolve().parent))
from av_ocr_metrics import observe
from av_ocr_ui_probe import copy_owned_client,sha

ENLABEL='Export saved. Invoice 2026.';RULABEL='Экспорт сохранён. Счёт 2026.'
ENBUTTON='Save';RUBUTTON='Сохранить'
FAMILIES=['Segoe UI','Consolas','Times'];SIZES=[10,14,20];THEMES=['light','dark'];LANGS=[('eng','latin'),('eng+rus','russian')]
LIGHT='#edf2f7';DARK='#102132'
WIDTH=880;HEIGHT=190


def make_cases(only):
    keys=set(only or [])
    cases=[]
    for family in FAMILIES:
        for size in SIZES:
            for theme in THEMES:
                for ocr_lang,text_lang in LANGS:
                    key=f'{family}/{size}/{theme}/{ocr_lang}'
                    if keys and key not in keys:continue
                    cases.append({'key':key,'family':family,'size':size,'theme':theme,'ocr_lang':ocr_lang,'text_lang':text_lang,'label':RULABEL if text_lang=='russian' else ENLABEL,'button':RUBUTTON if text_lang=='russian' else ENBUTTON})
    if not cases or (keys and keys!={case['key'] for case in cases}):raise ValueError('only selections do not match required matrix')
    return cases


def capture(root,label,button,case,hwnd,Image,ImageStat,dpi):
    theme=case['theme'];family=case['family'];size=case['size']
    root.configure(bg=LIGHT if theme=='light' else DARK)
    label.configure(font=(family,size,'bold'),fg='#111827' if theme=='light' else '#f4f6fa',bg=LIGHT if theme=='light' else DARK,padx=18,pady=12)
    button.configure(text=case['button'],font=(family,size),fg='#111827' if theme=='light' else '#f4f6fa',bg='#ffffff' if theme=='light' else '#314963',activebackground='#314963',activeforeground='#f4f6fa')
    for _ in range(4):root.update_idletasks();root.update();time.sleep(.012)
    root.update_idletasks();root.update()
    image,raw=copy_owned_client(hwnd,'printwindow',Image)
    obs={'label_class':label.winfo_class(),'button_class':button.winfo_class(),'label_widget_text':str(label.cget('text')),'button_widget_text':str(button.cget('text')),'title':root.title(),'family_requested':family,'font_actual':str(label.cget('font')),'button_actual_font':str(button.cget('font')),'point_size':size,'theme':theme,'bg_hex':root.cget('bg'),'fpix':{'label_height':label.winfo_height(),'label_width':label.winfo_width(),'button_height':button.winfo_height(),'button_width':button.winfo_width()},'dpi':dpi,'tk_scaling':float(root.tk.call('tk','scaling')),'window_size':[root.winfo_width(),root.winfo_height()]}
    if image is None or not raw.get('returned'):return None,raw,obs
    rgb=image.convert('RGB');raw['rgb_extrema']=rgb.getextrema();raw['uniform']=all(h==l for l,h in raw['rgb_extrema']);raw['distinct_rgb_values']=len(rgb.getcolors(maxcolors=rgb.width*rgb.height) or []);raw['channel_mean']=[round(v,5) for v in ImageStat.Stat(rgb).mean]
    return rgb,raw,obs


def run(args):
    if sys.platform!='win32':raise RuntimeError('Windows required for own Win32 Tk print capture')
    sys.path.insert(0,str(args.include_temp))
    from PIL import Image,ImageStat
    import tkinter as t
    native=args.engine.resolve();td=native.parent/'tessdata'
    if native.name.lower()!='tesseract.exe' or not native.is_file() or not (td/'eng.traineddata').is_file():raise ValueError('real local Tesseract engine with eng tessdata required')
    if args.repeats<1 or args.warmups<0:raise ValueError('repeats>=1, warmups>=0 required')
    args.output.mkdir(parents=True,exist_ok=True);cases=make_cases(args.only)
    langs=['eng']+(['rus'] if (td/'rus.traineddata').is_file() else [])
    ver=subprocess.run([str(native),'--version'],capture_output=True,timeout=15,check=True).stdout.decode('utf-8','replace')
    root=t.Tk();root.withdraw();root.title('AV OCR scale probe');root.geometry(f'{WIDTH}x{HEIGHT}+32+32');root.resizable(False,False)
    result={'schema':'agentview.ocr-scale.r0','status':'RUNNING','scope':'Own disposable Tk body via PrintWindow; full client PNG includes button, excludes Tk window title. Only 96dpi-equivalent Tk scaling, no DPI/scale sweep, no external desktop capture, no clicks or runtime integration.','environment':{'python':platform.python_version(),'pillow':Image.__version__,'native_version':ver.splitlines()[0],'native_sha256':sha(native),'tessdata_sha256':{l:sha(td/f'{l}.traineddata') for l in ['eng','rus','osd'] if (td/f'{l}.traineddata').is_file()},'available_langs':langs,'cli':'stdout -l OCR_LANG --oem 3 --psm 3','warmups':args.warmups,'repeats':args.repeats,'normalization':'none','timing_scope':'measured CLI Popen+communicate per captured PNG, includes native process setup with invocation; excludes Pillow/Python startup, rendering, window dwell, capture/PNG/hash/checks, warmups and serialization'},'cases':[],'errors':[]}
    def save():
        dest=args.output/'ocr-scale-results.json';temp=dest.with_suffix('.json.tmp');temp.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(temp,dest)
    try:
        label=t.Label(root,text=ENLABEL,font=('Segoe UI',20,'bold'),foreground='#111827',background=LIGHT,padx=18,pady=12)
        label.pack(anchor='w',padx=24,pady=(16,8))
        button=t.Button(root,text=ENBUTTON,font=('Segoe UI',10),command=lambda:None,padx=6,pady=4)
        button.pack(anchor='w',padx=24,pady=(0,6))
        root.update_idletasks();root.deiconify();root.lift();root.update()
        hwnd=root.winfo_id();u=c.WinDLL('user32',use_last_error=True);u.GetDpiForWindow.argtypes=[w.HWND];u.GetDpiForWindow.restype=w.UINT;dpi=u.GetDpiForWindow(hwnd)
        for idx,case in enumerate(cases):
            row={**case,'status':'NOT_MEASURED','capture':None,'output':None,'samples':[]}
            try:
                rgb,cap,obs=capture(root,label,button,case,hwnd,Image,ImageStat,dpi);row.update({'capture':cap,'observed_window':obs})
                if rgb is None or not cap.get('returned') or not cap.get('raw_rect') or cap['uniform']:
                    row['status']='OCR_UNAVAILABLE_INVALID_CAPTURE';result['cases'].append(row);save();continue
                bad=[l for l in case['ocr_lang'].split('+') if l not in langs]
                if bad:
                    row['status']='OCR_UNAVAILABLE_MISSING_LANG';row['missing_languages']=bad;result['cases'].append(row);save();continue
                name=f'{idx:02d}-{case["family"].replace(" ","")}-{case["size"]}-{case["theme"]}-{"mixed" if case["ocr_lang"]=="eng+rus" else "eng"}.png';p=args.output/name;rgb.save(p,'PNG');digest=sha(p);row['output']={'png':name,'sha256':digest,'dimensions':list(rgb.size)}
                def cli():
                    if sha(p)!=digest:raise RuntimeError('CAPTURE FILE CHANGED BEFORE OCR')
                    start=time.perf_counter_ns();cmd=[str(native),str(p),'stdout','-l',case['ocr_lang'],'--oem','3','--psm','3']
                    with subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc:
                        out,err=proc.communicate(timeout=45)
                    elapsed=(time.perf_counter_ns()-start)/1e6
                    if proc.returncode:raise RuntimeError('Tesseract exit='+str(proc.returncode)+' '+err.decode('utf-8','replace')[:180])
                    if sha(p)!=digest:raise RuntimeError('CAPTURE FILE CHANGED AFTER OCR')
                    return out.decode('utf-8','replace'),err.decode('utf-8','replace'),elapsed
                for _ in range(args.warmups):cli()
                for i in range(args.repeats):
                    text,err,ms=cli()
                    # Raw vs inline view distinct, never silently trim/zero-normalize. Replace newline control chars by a visual word gap.
                    views={'raw_whole_client_vs_component':{'label':observe(case['label'],text),'button':observe(case['button'],text)},'inline_view':{'label':observe(case['label'],text.replace('\r\n',' ')),'button':observe(case['button'],text.replace('\r\n',' '))}}
                    row['samples'].append({'repeat':i+1,'ms':ms,'raw_stdout':text,'raw_stdout_utf8_hex':text.encode('utf-8').hex(),'views':views,'stderr_sample':err})
                ts=[s['ms'] for s in row['samples']];row['summary']={'n':len(ts),'min_ms':min(ts),'median_ms':statistics.median(ts),'max_ms':max(ts),'unique_raw_outputs':sorted({s['raw_stdout'] for s in row['samples']}),'all_views_identical':all(s['views']==row['samples'][0]['views'] for s in row['samples'])};row['status']='MEASURED_FULL_CLIENT_CAPTURE';result['cases'].append(row);save()
            except Exception as exc:
                row['status']='CAPTURE_OR_OCR_ERROR';row['detail']=type(exc).__name__+': '+str(exc)[:300];row['traceback']=traceback.format_exc()[-1600:];result['errors'].append({'key':case['key'],'error':row['detail']});result['cases'].append(row);save()
        result['status']='MATRIX_RECORDED';save();return 0 if not result['errors'] else 2
    finally:
        try:root.destroy()
        except t.TclError:pass


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--engine',type=Path,required=True);p.add_argument('--include-temp',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--only',nargs='*');p.add_argument('--warmups',type=int,default=0);p.add_argument('--repeats',type=int,default=1);return run(p.parse_args(argv))


if __name__=='__main__':raise SystemExit(main())
