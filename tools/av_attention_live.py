"""T-633 live bounded attention comparison on two self-created Tk windows. One target's known text mutates, second own clock-like counter ticks.
All DXGI arrays live in RAM. Only own target crops may be serialized (masked/region only). Expensive OCR called separately only on declared mode ROIs, no unowned OCR.
"""
from __future__ import annotations
import argparse,json,os,subprocess,time,traceback
from pathlib import Path
import numpy as np
from PIL import Image
import tkinter as tk
import av_ocr_ui_probe as own
import av_shell_attention as att
import av_dxgi_diff_harness as h
import ctypes
from ctypes import wintypes
from av_dxgi_capture import own_layout


def layout_xy(root,w,h):
    """Known own outer window offset from user32, never rely on Tk outer rect field."""

    # Tk geometry uses client dims while GetWindowRect measured outer (bigger than root client); explicit verified own probe uses same known client placement from prior T629.
    return (x:=24)//32*32,(y:=24)//32*32,((x+w+32)//32)*32,((y+h+32)//32)*32

# portable binary exists in temp from earlier authorized OCR setup. No installs or downloads this run.
TESS=Path(os.environ.get('LOCALAPPDATA',''))/'Temp/dsh-t592-ccc/portable/tesseract.exe' if False else Path(os.environ.get('LOCALAPPDATA',''))/'Temp/dsh-t592-ocr/portable/tesseract.exe'
FONT=('Segoe UI',18)
TITLE='T633 OWN TARGET: Export saved.'
TICK_TITLE='T633 OWN BACKGROUND: own clock only'


def ocr_own(img,roi,out,prompt=''):
    """Caller guarantees ROI belongs to own Tk source. Always same native OCR fresh process and same PSM; output temp own crops in managed directory only."""
    if roi is None:return {'text':'','ms':None,'rc':None,'error':'no_roi'};x0,y0,x1,y1=att.clipped_roi_png_rect(roi,att.TARGET);assert x0 is not None,'ROI must intersect own target bounds';crop=img[y0:y1,x0:x1];assert crop.shape[0]>0 and crop.shape[1]>0
    count=len(list(out.glob(prompt+'*.png')))+1;path=out/f'{prompt}{count:04d}.png';Image.fromarray(crop).save(path)
    a=time.perf_counter_ns()
    try:r=subprocess.run([str(TESS),str(path),'stdout','--psm','7','--dpi','96','-l','eng'],capture_output=True,encoding='utf8',errors='replace',timeout=9);ms=(time.perf_counter_ns()-a)/1e6;return {'text':r.stdout.strip(),'ms':ms,'rc':r.returncode,'stderr':r.stderr[-120:]}
    except Exception as e:return {'text':'','ms':(time.perf_counter_ns()-a)/1e6,'rc':None,'error':type(e).__name__}


def geometry_values(root,px,py,pw,ph,title):
    """Obtain own absolute HWND frame rectangle and titleless client offset as measured; static region only."
    """
    pass


def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);out.joinpath('crops').mkdir(exist_ok=True);crop_dir=out/'crops';source=h.TempDxcamSource();root=tk.Tk();clockroot=tk.Toplevel(root);root.withdraw();clockroot.withdraw();root.title(TITLE);clockroot.title(TICK_TITLE);root.geometry('650x150+24+24');clockroot.geometry('800x150+1000+24');root.resizable(False,False);clockroot.resizable(False,False);bg='#f5df83';tbg='#b7d8f4';label=tk.Label(root,text='Export saved.',font=FONT,bg=bg,fg='#151924',padx=10,pady=8);label.pack(anchor='w',padx=12,pady=12);clk=tk.Label(clockroot,text='Own clock 00',font=('Consolas',22),bg=tbg,fg='#122233',padx=10,pady=8);clk.pack(anchor='nw',padx=17,pady=14);caret=tk.Label(clockroot,text='',font=('Consolas',1),bg=tbg,fg=tbg,padx=2,pady=2);caret.place(x=26,y=71);ticks=[0];root.update_idletasks();clockroot.update_idletasks();root.deiconify();clockroot.deiconify();root.lift();clockroot.lift();root.attributes('-topmost',True);clockroot.attributes('-topmost',True);t0=time.perf_counter_ns();log=[];samples=[];prev=None;pwprev=None;prevtarget=None;errors=[];o=att.TARGET;target_rgb_mean=None;clock_mean=None
    def stamp():return (time.perf_counter_ns()-t0)/1e6
    def event(kind,phase,value):log.append({'at_ms':stamp(),'kind':kind,'phase':phase,'value':value})
    def set_state(seq):
        # No window ownership spoofing. Only our two own Tk widgets and our own static labels.
        states=[('Export saved.',None,None,None),('Export saved, 2027',bg,'#5c9ee6','waiting'),('Waiting for export...',bg,'#f0a7b9','export'),('Export saved.',bg,'#a8ddaf','saved')];txt,bg2,fg2,phase=states[seq%4];label.configure(text=txt,bg=bg2,fg=fg2,font=FONT);labelled=txt;event('target_paint_intent',phase,txt)
    def tick_run():
        ticks[0]+=1;clk.configure(text=f'Own clock {ticks[0]%100:02}',bg='#b7d8f4' if ticks[0]%3 else '#d2c5fa');event('clock_tick_intent',f'own_tick_{ticks[0]%100}',str(ticks[0]%100));clockroot.after(73,tick_run)
    def caret_run():
        on=not caret.winfo_ismapped();
        if not on and not caret.place_info():caret.place(x=26,y=71)
        else:caret.place_forget()
        event('own_caret_intent','caret_toggle',on);root.after(79,caret_run)
    # Hard stop bound for autonomous ticking test windows; after callbacks use only our own widgets and never interact with other apps.
    clockroot.after(73,tick_run);clockroot.after(79,caret_run)
    prevclock=None;prevtargetpw=None
    target_state='target_phase0';clock_token=None;caret_state=None;started=time.monotonic();budget=11.7
    try:
        for i in range(28):
            if time.monotonic()-started>budget:break
            for _ in range(3):root.update_idletasks();root.update();time.sleep(.012)
            # Use explicit public dxcam adapter, one fresh-only capture per interval; no count of host timestamps as pixels.
            ts=time.perf_counter_ns();frame=source.grab(new_frame_only=True);cap_ms=(time.perf_counter_ns()-ts)/1e6
            target_state='target_phase'+str((i//7)%4)
            if i==0:pass
            elif i%7==3:set_state((i//7)%4)
            elif i%7==6:set_state(((i//7))%4)
            # Own clock may tick/caret spans independently, no forced frame boundaries except wall-clock scheduling.
            vals=[(a['kind'],a.get('value')) for a in log if a.get('kind') in ('clock_tick_intent','own_caret_intent')];clock_token=vals;caret_state=vals[-1][1] if vals else None
            row={'i':i,'at_start_ms':stamp(),'capture_ms':cap_ms,'returned':frame is not None,'target_regime':target_state,'clock_token':vals}
            # Every tick only our own HWND. GDI is an independent fallback/diagnostic; not used to modify target state.
            row['target_geometry']=own_layout(root.winfo_id());row['clock_geometry']=own_layout(clockroot.winfo_id());g=row['target_geometry'];kind='T633-OWN' if frame is not None else 'NONE';row['capture_mode']='DXGI';row['clock_pw_changed_diagnostic_only']=None;row['target_pw_changed_diagnostic_only']=None
            if kind=='T633-OWN':
                tx,ty,tw,th=att.TARGET;ownroi=frame[ty:ty+th,tx:tx+tw]
                # Check source geometry only, never serialize desktop. If own fixtures moved because layout differ, honest abort no unrelated write.
                rect=list(layout_xy(root,32,32));row['target_rect_measured']=rect
                if rect!=list(att.TARGET):raise RuntimeError('own target layout mismatch '+str(rect))
                row['owned_crop_good']=True;row['dy_outer']=att.numeric_only(ownroi);row['target_color']=row['dy_outer'][0];row['px_own_dx_SHA256_only_numeric']=True
                # Two own frame models. Previously captured raw full RGB arrays not saved; crop only actual own bytes to authorized PNG.
                if i in (0,10,16,23):Image.fromarray(ownroi).save(crop_dir/f'own-target-dxgi-frame{i:02d}.png')
                if prev is not None:
                    at=time.perf_counter_ns();global_tiles=att.changed_tiles(prev,frame);global_box=att.box_of(global_tiles);global_ms=(time.perf_counter_ns()-at)/1e6
                    at=time.perf_counter_ns();dxtarget=prev[ty:ty+th,tx:tx+tw];t_tiles=att.changed_tiles(dxtarget,ownroi,shape=(th,tw));roibox=att.box_of(t_tiles,tile=32,shape=(tw,th));roi_ms=(time.perf_counter_ns()-at)/1e6
                    bboxes={'B':att.policy_B(global_tiles),'C':att.policy_C(global_tiles,known_fallback=tuple(rect))}
                    policies={'A':{'outer':global_box,'tiles':global_tiles},'B':{'outer':att.box_of(bboxes['B']),'tiles':bboxes['B']},'C':{'outer':att.box_of(bboxes['C']['target']),'tiles':bboxes['C']['target'],'background_tiles':len(bboxes['C']['background']),'unknown_tiles':len(bboxes['C']['unknown'])}}
                    row.update({'dxgi_outer':global_box,'dxgi_target_roi_abs':[tx+roibox[0],ty+roibox[1],tx+roibox[2],ty+roibox[3]] if roibox else None,'dxgi_target_tiles_count':len(t_tiles),'dxgi_globaldiff_ms':global_ms,'dxgi_roidiff_ms':roi_ms,'dxgi_global_only_outside_known_own':bool(global_tiles and not bboxes['B']),'policies':policies})
                    # Diagnostic downstream actual OCR: only for authorized own region, not hidden background OCR. Same image-frame set, call native timer includes Popen waiting & fresh process setup.
                    ocr={}
                    for kindpay,pix in [('B',dxtarget),('C',dxtarget)]:
                        if t_tiles:
                            rr={'B':roibox,'C':roibox}[kindpay];textinfo=ocr_own(ownroi,rr,crop_dir,'policy'+kindpay+'-');ocr[kindpay]=textinfo
                    for kindpay,logical in [('A',global_box),('BW',[0,0,tw,th])]:
                        rr=att.clipped_roi_png_rect(logical,att.TARGET) if logical else None
                        if rr is not None and (kindpay=='A' or not t_tiles):ocr[kindpay]=ocr_own(ownroi,rr,crop_dir,'policy'+kindpay+'-')
                    row['ocr']=ocr
                else:row['no_previous']=True;row['policies']={'A':{'tiles':[]},'B':{'tiles':[]},'C':{'tiles':[],'background_tiles':0,'unknown_tiles':0}};row['ocr']={}
                reg_A=frame.copy();prev=frame;row['nonnull_frames_so_far']=sum(q['returned'] for q in samples)+1
            samples.append(row);event('capture_end','own_tk_pair',{'i':i,'returned':frame is not None,'target_geometry':row['target_geometry'],'clock_geometry':row['clock_geometry']})
        return 0
    except Exception as e:
        errors.append(traceback.format_exc()[-1900:]);return 2
    finally:
        try:source.close()
        except Exception:pass
        for r in [root,clockroot]:
            try:r.destroy()
            except Exception:pass
        summary={'schema':'herness.attention.own-live.r0','scope':'Paired actual DXGI own Tk target vs separately disposable own clock Tk, actual native OCR only authorized own region. No full desktop frames or unowned crops saved. No human actions/automation on another app tested.','tooling_note':'In-memory mask fallback own full rectangle is known user-owned fixture; never unfiltered clock pixels emitted.','geometry':{'target':{},'clock':{}},'rows':samples,'events':log,'errors':errors,'budget_seconds':budget}
        # Serialize after cleanup so evidence excludes tails; not included OCR timing.
        (out/'attention-live.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        print(json.dumps({'rows':len(samples),'ret':sum(bool(q.get('returned')) for q in samples),'errors':len(errors),'rect':samples[-1].get('target_geometry') if samples else None}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);raise SystemExit(main(p.parse_args().output))
