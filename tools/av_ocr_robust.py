"""T-610 bounded OCR reliability: six own Tk captures (Segoe/Consolas/Times x light/dark), all 16/20/24pt buttons.
N=20 independent native CLI invocations per each (capture, size, PSM) with explicit same PNG; no foreign screen/input.
Does not restart Tk for each repeat; within-capture repeated OCR variability (same source), not cross-capture reliability.
"""
from __future__ import annotations
import argparse
import ctypes as c
from ctypes import wintypes as w
import hashlib
import json
import math
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
import time
import traceback

sys.path.insert(0,str(Path(__file__).resolve().parent))
from av_ocr_ui_probe import copy_owned_client,sha as file_sha
from av_ocr_metrics import observe

W,H=1250,500
FONTS=['Segoe UI','Consolas','Times'];THEMES=['light','dark'];SIZES=[16,20,24];PSMS=[7,10];N=20
LIGHT='#e8eef5';DARK='#19293e'
TARGET='Save';REFERENCE={'top_label':'Export saved. Invoice 2026.','top_button':'Save'}


def wilson(hits,n,z=1.959963984540054):
    if n<=0 or not 0<=hits<=n:raise ValueError('hits,n bounds')
    # Two-sided interval from independent Bernoulli model of repeat OCR outputs. Not cluster adjustment for reuse of source PNG.
    p=hits/n;l=p+z*z/(2*n);d=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n));den=1+z*z/n
    return {'hit_rate':p,'lower':max(0,(l-d)/den),'upper':min(1,(l+d)/den),'method':'Wilson score, z=1.959963984540054, N=20; descriptive same-capture invocation condition; no guaranteed generalization to independently drawn captures/windows'}


def cases():
    return [{'id':f'{f.replace(" ","")}/{theme}/mixin','font':f,'theme':theme} for f in FONTS for theme in THEMES]


def capture_form(root,label,button,case):
    family=case['font'];theme=case['theme'];display=family+' — AV own OCR'
    root.title(display);islight=theme=='light';bg=LIGHT if islight else DARK;fg='#142334' if islight else '#f4f8ff';buttonbg='#ffffff' if islight else '#324d6b';limit='#567ca0'
    root.configure(bg=bg);label.configure(text=REFERENCE['top_label'],font=('Segoe UI',16,'normal'),fg=fg,bg=bg,padx=6,pady=6)
    for i,size in enumerate(SIZES):
        button[i].configure(text=TARGET,font=(family,size,'normal'),fg=fg,bg=buttonbg,activebackground=limit,activeforeground=fg,padx=8,pady=6,highlightthickness=1)
    for _ in range(9):root.update_idletasks();root.update();time.sleep(.025)
    buttons=[]
    for i,size in enumerate(SIZES):
        b=button[i];rect=[b.winfo_rootx()-root.winfo_rootx(),b.winfo_rooty()-root.winfo_rooty(),b.winfo_width(),b.winfo_height()]
        assert min(rect[:2])>=10 and rect[0]+rect[2]+8<=W and rect[1]+rect[3]+8<=H,('geometry outside planned capture',rect)
        buttons.append({'size':size,'widget_xywh':rect,'font_actual':str(b.cget('font')),'text_widget':str(b.cget('text'))})
    return display,buttons


def run(args):
    if sys.platform!='win32':raise RuntimeError('Windows required for own PrintWindow capture')
    sys.path.insert(0,str(args.include_temp));from PIL import Image
    import tkinter as t
    native=args.engine.resolve();td=native.parent/'tessdata'
    if native.name.lower()!='tesseract.exe' or not native.is_file() or not (td/'eng.traineddata').is_file():raise ValueError('actual local tesseract with eng needed')
    if not args.repeats>0:raise ValueError('repeat count positive')
    args.output.mkdir(parents=True,exist_ok=True)
    r={'schema':'agentview.ocr.robust.r0','status':'RUNNING','scope':'Quantify OCR on six distinct own disposable classic Tk captures. All 3 sizes in one screenshot per font+theme; sizes not independent forms. Native OCR only (eng). No Notepad, user inputs/external apps or actual Save.', 'reference':REFERENCE,'target_button':TARGET,'design':{'fonts':FONTS,'themes':THEMES,'sizes_tk_points':SIZES,'psms':PSMS,'repeats_per_psm_and_size':args.repeats,'independence':'distinct new native CLI process each invoke on same capture PNG. Deliberate fixed-source repeatability, not cross-capture independence; repeated outputs correlated by fixed pixels.','not_tested':'no Russian/aliases/whitelists/combination x4 vs native rerender; not rasterized labels and no pixel edits. No fitted/re-selected subsets; both PSM rows included.','false_negative':'Rates are hits when exact stripped-newline text equals Save; raw stdout/CER have native CRLF. Failure can be empty/wrong/partial/punctuation.','timing_scope':'steady-state measured repeated CLI Popen+communicate on fixed hash-pinned screenshot; starts after one unrecorded native warmup per PSM/capture (included in process count not samples); excludes rendering/capture/Pillow init/resizing/hash, warmup and total JSON time. No capture/UI/action latency.'},'environment':{'python':sys.version.split()[0],'pillow':Image.__version__,'native_sha256':file_sha(native),'eng_traineddata_sha256':file_sha(td/'eng.traineddata'),'native_version':subprocess.run([str(native),'--version'],capture_output=True,timeout=15,check=True).stdout.decode('utf8','replace').splitlines()[0]},'cases':[],'errors':[]}
    summary_path=args.output/'robust-summary.json'
    def save():
        tmp=summary_path.with_suffix('.json.tmp');tmp.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(tmp,summary_path)
    root=t.Tk();root.withdraw();root.geometry(f'{W}x{H}+32+32');root.resizable(False,False)
    label=t.Label(root,text=REFERENCE['top_label']);label.pack(anchor='w',padx=24,pady=(14,4))
    row=t.Frame(root);row.pack(anchor='w',padx=24,pady=(9,6));buttons=[];captures=[]
    # All buttons in one static row. Created once, colored differently, no scaling reassignment or resizing; each has real button class.
    for size in SIZES:
        b=t.Button(row,text=TARGET,font=('Segoe UI',size,'normal'),command=lambda:None);b.pack(side='left',padx=(0,28));buttons.append(b)
    root.update_idletasks();root.deiconify();root.lift();root.update()
    try:
        for case in cases():
            name=case['id'];caprec={'id':name,**case,'status':'NOT_MEASURED','groups':[]};r['cases'].append(caprec);save()
            title,bounds=capture_form(root,label,buttons,case)
            pic,frame=copy_owned_client(root.winfo_id(),'printwindow',Image);assert frame.get('returned') and not frame.get('error') and pic is not None,frame
            full=pic.convert('RGB');ext=full.getextrema();distinct=len(full.getcolors(maxcolors=full.width*full.height) or []);assert not all(lo==hi for lo,hi in ext) and distinct>=100,'uniform/weak own capture'
            image_path=args.output/f'{name.replace("/","_")}.png';full.save(image_path,'PNG');imgsha=file_sha(image_path);assert full.size==(W,H)
            caprec.update({'title_widget':title,'capture':frame,'capture_png':image_path.name,'png_sha256':imgsha,'full_size':list(full.size),'pixels_distinct':distinct,'rgb_extrema':ext,'buttons_geometry':bounds});save()
            for spec in bounds:
                size=spec['size'];b=spec['widget_xyxy'] if 'widget_xyxy' in spec else spec['widget_xywh'];x,y,w0,h0=b;box=[x-7,y-7,x+w0+7,y+h0+7];tile=full.crop(tuple(box));tile_path=args.output/f'{name.replace("/","_")}_s{size}.png';tile.save(tile_path,'PNG');tilesha=file_sha(tile_path);assert tile.width>5 and tile.height>5
                groups=[]
                for psm in PSMS:
                    j={'font':case['font'],'theme':case['theme'],'size_Tk_points':size,'PSM':psm,'model':'eng','oem':1,'whitelist':False,'ROI':box,'crop_png':tile_path.name,'crop_sha256':tilesha,'runs':[]};groups.append(j);caprec['groups']=[g for g in caprec['groups'] if (g['size_Tk_points'],g['PSM'])!=(size,psm)]+[j]
                    cmd=[str(native),str(tile_path),'stdout','-l','eng','--oem','1','--psm',str(psm)]
                    def call():
                        before=time.perf_counter_ns()
                        with subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL) as proc:
                            out,err=proc.communicate(timeout=35)
                        ms=(time.perf_counter_ns()-before)/1e6
                        if proc.returncode:raise RuntimeError('OCR_EXIT '+str(proc.returncode)+' '+err.decode('utf8','replace')[:160])
                        return out,err,ms
                    raw,err,ignored=call() # deliberately excluded unmeasured warmup, every actual repeat remains in run records
                    j['warmup_result']={'stdout':raw.decode('utf8','replace'),'excluded_from_samples':True}
                    for i in range(1,args.repeats+1):
                        out,err,ms=call();text=out.decode('utf8','replace');assert file_sha(tile_path)==tilesha
                        met=observe(TARGET,text);j['runs'].append({'run':i,'ms':ms,'raw_stdout':text,'raw_hex':out.hex(),'raw_cer':met['cer'],'raw_character_bag_recall':met['character_bag_recall'],'raw_whitespace_word_bag_recall':met['whitespace_word_bag_recall'],'exact_save_after_newline_only':text.strip('\r\n')==TARGET});save()
                    hits=sum(x['exact_save_after_newline_only'] for x in j['runs']);times=[x['ms'] for x in j['runs']];j.update({'successes':hits,'N':len(times),'exact_rate':hits/len(times),'wilson_95':wilson(hits,len(times)),'median_ms':statistics.median(times),'min_ms':min(times),'max_ms':max(times),'median_raw_cer':statistics.median(x['raw_cer'] for x in j['runs']),'min_raw_cer':min(x['raw_cer'] for x in j['runs']),'max_raw_cer':max(x['raw_cer'] for x in j['runs']),'raw_values':sorted({x['raw_stdout'] for x in j['runs']})});save()
            samples=[(g['size_Tk_points'],g['PSM']) for g in caprec['groups']];assert sorted(samples)==sorted((s,p) for s in SIZES for p in PSMS);caprec['status']='MEASURED';captures.append(caprec);save()
        # Condition-level counts are across six fixed captures for a given size+PSM; descriptive, no independent-app claim.
        r['pooled_by_size_PSM']=[{'size_Tk_points':size,'PSM':psm,'hits':sum(g['successes'] for c in captures for g in c['groups'] if g['size_Tk_points']==size and g['PSM']==psm),'N':len(captures)*args.repeats} for size in SIZES for psm in PSMS]
        r['status']='RECORDED_SIX_OWN_CAPTURES';closing={'one_call_measured_ms_scope':'Native CLI Popen+communicate on saved button crop, includes native process initialization/stdio. Excludes render, capture/crop/encode, QA, dependency startup and warmup; does not measure UI latency, capture failure or unrelated session delays.','scope_limits':'Rates apply to fixed pixels per font/theme; sizes/columns share row and row frames in other captures. Independent samples are separate OCR processes, not distinct screenshots or providers. No claim natural arbitrary apps/actions.'};r['scope_notes']=closing;save();return 0
    except Exception as exc:
        r['status']='ERROR_OR_PARTIAL';r['errors'].append({'detail':type(exc).__name__+': '+str(exc)[:280],'traceback':traceback.format_exc()[-1300:]});save();return 2
    finally:
        try:root.destroy()
        except t.TclError:pass


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--engine',type=Path,required=True);p.add_argument('--include-temp',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--repeats',type=int,default=N);return run(p.parse_args(argv))
if __name__=='__main__':raise SystemExit(main())
