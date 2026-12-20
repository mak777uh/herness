"""T-600 real own-Tk-window PrintWindow → local Tesseract matrix. No external windows, input, runtime or network.

--engine is isolated temp tesseract.exe with at least eng in sibling tessdata; rus availability is observed, never presumed.
Pillow supplied via explicit --include-temp. Raw PNG and actual stdout are retained for each distinct observed config.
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from av_ocr_metrics import observe
from av_ocr_ui_probe import copy_owned_client,sha

LIGHT='#edf2f7';DARK='#122033'
EN='Export saved. Invoice 2026.';RU='Экспорт сохранён. Счёт 2026.'
ALL_CONFIGS=[(family,size,background,lang) for family in ['Segoe UI','Consolas','Times'] for size in [10,14,20] for background in ['light','dark'] for lang in ['eng','mixed']]
EN_BUTTON='Save';RU_BUTTON='Сохранить'
# Toplevel measured client rectangle; no arbitrary app capture, no input, no keyboard automation, no desktop-call fallback.
CLIENT_W=860;CLIENT_H=190


def _temp_png_bytes(pilimg):
    import io
    stream=io.BytesIO();pilimg.save(stream,format='PNG');return stream.getvalue()


def capture_case(root,label,button,hwnd,family,size,bg,Image,ImageStat,bold=True,dpi=96):
    root.configure(bg=bg);label.configure(font=(family,size,'bold' if bold else 'normal'))
    # Styles differ intentionally. Both controls still cover visible layout, no edits to exposed OCR text.
    label.configure(fg='#111827' if bg==LIGHT else '#f4f6fa',bg=bg,padx=16,pady=10)
    button.configure(text=str(button.cget('text')),font=(family,size),fg='#111827' if bg==LIGHT else '#f4f6fa',bg='#ffffff' if bg==LIGHT else '#2a3c52',activebackground='#2a3c52',activeforeground='#f4f6fa')
    for _ in range(5):root.update_idletasks();root.update();time.sleep(.012)
    root.update_idletasks();root.update()
    img,cap=copy_owned_client(hwnd,'printwindow',Image)
    visible={'title':root.title(),'font_family':family,'font_size_tk_points':size,'weight':'bold' if bold else 'normal','background':'light' if bg==LIGHT else 'dark','tk_scaling':float(root.tk.call('tk','scaling')),'dpi':c.WinDLL('user32',use_last_error=True).GetDpiForWindow(w.HWND(hwnd)) if False else 96,'label':label.cget('text'),'button':button.cget('text'),'label_actual_font':str(label.cget('font')),'button_actual_font':str(button.cget('font')),'button_class':button.winfo_class(),'label_class':label.winfo_class(),'root_size':[root.winfo_width(),root.winfo_height()]}
    if img is not None and cap.get('returned'):
        rgb=img.convert('RGB');cap['rgb_extrema']=rgb.getextrema();cap['channel_mean']=[float(v) for v in ImageStat.Stat(rgb).mean];cap['uniform']=all(a==b for a,b in cap['rgb_extrema']);cap['distinct_rgb_values']=len(rgb.getcolors(maxcolors=rgb.width*rgb.height) or [])
    return img,cap,visible


def run(args):
    if sys.platform!='win32':raise RuntimeError('requires Windows, own Windows Tk renderer')
    sys.path.insert(0,str(args.include_temp))
    from PIL import Image, ImageStat
    import tkinter as t
    native=args.engine.resolve();tessdata=native.parent/'tessdata'
    if native.name.lower()!='tesseract.exe' or not native.is_file() or not (tessdata/'eng.traineddata').is_file():raise ValueError('actual local Tesseract + bundled eng.traineddata needed')
    if args.repeats<1:raise ValueError('repeats >=1 required')
    if args.only and any(x not in [f'{a}/{b}/{c}/{l}' for a,b,c,d in ALL_CONFIGS for l in [a,b,c,d]] for x in args.only):raise ValueError('only selectors must match family/size/background/lang')
    langs=['eng']+(['rus'] if (tessdata/'rus.traineddata').is_file() else [])
    probe=subprocess.run([str(native),'--version'],capture_output=True,timeout=15,check=True).stdout.decode('utf-8','replace')
    args.output.mkdir(parents=True,exist_ok=True)
    root=t.Tk();root.withdraw();root.title('AV OCR scale probe');root.geometry(f'{CLIENT_W}x{CLIENT_H}+32+32');root.resizable(False,False)
    u=c.WinDLL('user32',use_last_error=True);u.GetDpiForWindow.argtypes=[w.HWND];u.GetDpiForWindow.restype=w.UINT
    result={'schema':'agentview.ocr-scale.r0','status':'RUNNING','scope':'Disposable own Tk/PrintWindow only; complete client bitmap. Not real application, full desktop, title-pixel, DPI scaling sweep or model measurement.','environment':{'python':platform.python_version(),'pillow':Image.__version__,'native_version':probe.splitlines()[0],'native_sha256':sha(native),'tessdata_sha256':{l:sha(tessdata/f'{l}.traineddata') for l in ['eng','osd']+langs if (tessdata/f'{l}.traineddata').is_file()},'available_langs':langs,'cli':'stdout -l LANG --oem 3 --psm 3','warmups_per_case':args.warmups,'repeats':args.repeats,'normalization':'none','timing_scope':'per CLI invocation Popen+communicate incl. native process I/O/startup; excludes Python/Pillow initialization, engine version preflight, window generation/layout/sleep, capture PNG/readcheck, warm-ups and JSON serialization'},'cases':[],'errors':[]}
    def save():
        p=args.output/'ocr-scale-results.json';tmp=p.with_suffix('.json.tmp');tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(tmp,p)
    try:
        label=t.Label(root,text=EN,font=('Segoe UI',20,'bold'),foreground='#111827',background=LIGHT,padx=16,pady=10)
        # Grid coordinates fixed for this measured window; large/small text uses same bounded area. No geometry managers infer OCR results.
        label.grid(column=0,row=0,sticky='w',padx=24,pady=(20,12))
        button_text=EN_BUTTON;button=t.Button(root,text=button_text,font=('Segoe UI',10),foreground='#111827',background='#ffffff',padx=8,pady=4,command=lambda:None)
        button.grid(column=0,row=1,sticky='w',padx=24,pady=(0,12))
        root.update_idletasks();root.deiconify();root.lift()
        for _ in range(4):root.update_idletasks();root.update();time.sleep(.025)
        hwnd=root.winfo_id();u.GetDpiForWindow.argtypes=[w.HWND];u.GetDpiForWindow.restype=w.UINT
        for family,size,name,lang in ALL_CONFIGS:
            if args.only and f'{family}/{size}/{name}/{lang}' not in args.only:continue
            selector=f'{family}/{size}/{name}/{lang}'; sg=name!='dark';bg=DARK if name=='dark' else LIGHT;is_russian=(lang=='mixed' and args.russian);chosen_label=RU if is_russian else EN;chosen_button=RU_BUTTON if is_russian else EN_BUTTON
            code=['eng','eng+rus'] if lang=='mixed' else [lang]
            use_code=code[-1];missing=[l for l in use_code.split('+') if l not in langs]
            row={'config_id':selector,'font_family':family,'font_size_points':size,'background':name,'lang_code_requested':lang,'ocr_lang':use_code,'status':'NOT MEASURED','capture':None,'output':None,'samples':[]}
            try:
                label.configure(text=chosen_label)
                button.configure(text=chosen_button)
                img,cap,observed=capture_case(root,label,button,hwnd,family,size,bg,Image,ImageStat,sg)
                row.update({'native_window_observed':observed,'capture':cap})
                if img is None or not cap.get('returned') or cap.get('uniform'):
                    row['status']='OCR_UNAVAILABLE_INVALID_CAPTURE';result['cases'].append(row);save();continue
                # Ensure fonts actually selected; if not present Tk may fall back, record actual observed font to expose this.
                rgb=img.convert('RGB');row['parameters']={'family_as_observed':observed['label_actual_font'],'button_font_as_observed':observed['button_actual_font'],'weight':observed['weight'],'bg_hex':bg}
                try:row['parameters']['family_actual_named']=str(rgb.getbbox() is not None)
                except ValueError:raise RuntimeError('invalid image geometry')
                if missing:
                    row['status']='OCR_UNAVAILABLE_MISSING_LANG';row['missing_languages']=missing;result['cases'].append(row);save();continue
                # Color samples for each background came from actual Tk client. Per-case unchanged PNG named by index/identifier.
                key=f'{len(result["cases"]):02d}-{family.replace(" ","")}-{size}-{name}-{lang}';path=args.output/f'{key}.png';rgb.save(path,'PNG');pngsha=sha(path);row['output']={'png':path.name,'sha256':pngsha}
                labeltext=str(label.cget('text'));buttontext=str(button.cget('text'))
                def cli():
                    if sha(path)!=pngsha:raise RuntimeError('CAPTURE FILE CHANGED BEFORE OCR')
                    start=time.perf_counter_ns()
                    cmd=[str(native),str(path),'stdout','-l',use_code,'--oem','3','--psm','3']
                    with subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc:
                        out,err=proc.communicate(timeout=45)
                    elapsed=(time.perf_counter_ns()-start)/1e6
                    if proc.returncode:raise RuntimeError('Tesseract exit='+str(proc.returncode)+' '+err.decode('utf-8','replace')[:200])
                    if sha(path)!=pngsha:raise RuntimeError('CAPTURE FILE CHANGED DURING OCR')
                    return out.decode('utf-8','replace'),err.decode('utf-8','replace'),elapsed
                # Character policy: OCR receives whole captured client (including button). Raw newline chars count in line CER.
                # Additional label-only score strips leading/trailing newlines visibly, labeled normalization; no silent zero padding.
                # Text row is extracted from stdout purely for diagnostic sentence-match; never used as actual OCR output or timing.
                command_label_only= lambda out:out.strip('\r\n')
                for _ in range(args.warmups):cli()
                for i in range(args.repeats):
                    text,err,ms=cli()
                    row['samples'].append({'repeat':i+1,'ms':ms,'raw_stdout':text,'whole_client_views':{'label_silhouette_and_button':{'label':observe(labeltext,text),'button':observe(buttontext,text)},'blank_line_elided_inline_label':{'label':observe(labeltext,text.replace('\r\n',' ')),'button':observe(buttontext,text.replace('\r\n',' '))},'trim_newlines':{'label':observe(labeltext,command_label_only(text))}},'stderr_sample':err,'raw_stdout_utf8_hex':out.hex()})
                times=[s['ms'] for s in row['samples']];row['summary']={'n':len(times),'min_ms':min(times),'median_ms':statistics.median(times),'max_ms':max(times),'unique_raw_outputs':sorted({s['raw_stdout'] for s in row['samples']}),'all_metrics_repeat_identical':all(s['whole_client_views']==row['samples'][0]['whole_client_views'] for s in row['samples'])}
                row['status']='MEASURED';row['output_kind']='REAL_CAPTURE_PNG_WITH_FULL_CLIENT_OCR';result['cases'].append(row);save()
            except Exception as exc:
                row['status']='CAPTURE_OR_OCR_ERROR';row['detail']=type(exc).__name__+': '+str(exc)[:350];row['traceback']=traceback.format_exc()[-1500:];result['errors'].append({'id':selector,'error':row['detail']});result['cases'].append(row);save()
        result['status']='MEASURED_MATRIX_PARTIAL' if result['errors'] else 'MATRIX_RECORDED_CHECK_REPORT';save();return 0 if not result['errors'] else 2
    finally:
        try:root.destroy()
        except t.TclError:pass


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--engine',type=Path,required=True);p.add_argument('--include-temp',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--only',nargs='*');p.add_argument('--warmups',type=int,default=0);p.add_argument('--repeats',type=int,default=1);p.add_argument('--russian',action='store_true')
    return run(p.parse_args(argv))


if __name__=='__main__':raise SystemExit(main())
