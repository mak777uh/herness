"""T-636 observations driver. Numeric full/local diff, OCR gated actual own widget phases only. Never serializes original full frames.
"""
from __future__ import annotations
import json,time,traceback,argparse,ctypes
from ctypes import wintypes
from pathlib import Path
import numpy as np
from PIL import Image
import tkinter as tk
import av_dxgi_diff_harness as h,av_shell_attention as p,av_ocr_ui_probe as own
from av_ocr_robust import wilson
from av_attention_live import ocr_own
from av_attention_runner import configure_state


def stats(a):
    if not a:return {'n':0,'p50':None,'p95':None,'max':None}
    a=sorted(a);n=len(a);return {'n':n,'p50':a[(n-1)//2],'p95':a[(n*95+99)//100-1],'max':a[-1]}


def main(out):
    E=Path(out);(E/'crops').mkdir(parents=True,exist_ok=True);D=E/'crops';configure_state();source=h.TempDxcamSource();r=tk.Tk();r.withdraw();r.title('T636 self-owned target');r.geometry('650x150+24+24');r.resizable(False,False);r.configure(bg='#f6df7a');label=tk.Label(r,text='Export saved.',font=('Segoe UI',18),fg='#131c2b',bg='#f6df7a',padx=10,pady=8);label.pack(anchor='w',padx=12,pady=12);r.deiconify();r.lift();r.attributes('-topmost',True);r.update_idletasks();r.update();x0=r.winfo_rootx();y0=r.winfo_rooty();w,height=r.winfo_width(),r.winfo_height();rr=(x0,y0,x0+w,y0+height);assert w==650 and height==150 and x0==33 and y0==62
    clk=tk.Toplevel(r);clk.withdraw();clk.title('T636 self-owned ticking clock');clk.geometry('450x150+1060+24');clk.resizable(False,False);clk.configure(bg='#b7d8f4');ctl=tk.Label(clk,text='Own clock 00',font=('Consolas',19),bg='#b7d8f4',fg='#122133',padx=10,pady=8);ctl.pack(anchor='nw',padx=12,pady=12);clk.deiconify();clk.lift();caret=tk.Label(clk,text='I',font=('Consolas',10),bg='#122133',fg='#122133',padx=1,pady=0);caret.place(x=32,y=50);ticks=[0];r.assign=[];prev=None;prevpw=None;rows=[]
    allowed=['Export saved.','Export saved, 2027','Waiting for export...'];phase_words=allowed+[allowed[3 % len(allowed)]]
    def tick_run():
        ticks[0]+=1;ctl.configure(text='Own clock '+f'{ticks[0]%100:02}');caret.place(x=32+(ticks[0]%2)*7,y=50);caret.lift();clk.after(39,tick_run)
    def waiting():
        # UI cadence settling, not a measured process latency or performance assertion; only own widgets pumped.
        try:
            for k in range(12):r.update_idletasks();r.update();clk.update_idletasks();clk.update();time.sleep(.02)
        except Exception as e:err.append(repr(e));raise
    phase=[0];err=[];events=[];wall=time.perf_counter_ns();budget=15.5;clk.after(39,tick_run)
    try:
        for i in range(66):
            if (time.perf_counter_ns()-wall)/1e9>budget:break
            r.update_idletasks();r.update();clk.update_idletasks();clk.update();time.sleep(.022)
            at=time.perf_counter_ns();frame=source.grab(new_frame_only=True);cap=(time.perf_counter_ns()-at)/1e6;row={'i':i,'returned':frame is not None,'capture_ms':cap};rows.append(row)
            if frame is None:time.sleep(.025);continue
            ownpx=frame[y0:y0+height,x0:x0+w].copy();assert ownpx.shape==(150,650,3);means=[round(float(v),2) for v in ownpx.mean((0,1))];row['own_dxgi_mean_rgb']=means;row['target_phase_reported']=phase[0]%4;row['target_text']=allowed[phase[0]%4];
            if i==0:
                if not np.array_equal(ownpx, np.zeros_like(ownpx)):Image.fromarray(ownpx).save(D/'own-target-yellow-client.png')
            if prev is not None:
                gid=len([q for q in rows[:-1] if q.get('returned')]);before=time.perf_counter_ns();gt=p.changed_tiles(prev,frame,(1080,1920));fullms=(time.perf_counter_ns()-before)/1e6;before=time.perf_counter_ns();lt=p.changed_tiles((oldpx),ownpx,(150,650));localms=(time.perf_counter_ns()-before)/1e6
                rect=list(rr);bt=p.policy_B(gt);pc=p.policy_C(gt,target=rect,tick=(1056,32,1536,192),known_fallback=rect);row.update({'outer_full':p.box_of(gt),'global_tiles':len(gt),'full_ms':fullms,'local_tiles':len(lt),'local_rel':p.box_of(lt,shape=(150,650)),'local_ms':localms,'B_tiles':len(bt),'C_target_tiles':len(pc['target']),'C_background_tiles':len(pc['background']),'C_unknown_tiles':len(pc['unknown']),'B_first_matchesown':p.box_of(lt,shape=(150,650)) is not None and [bt[0][0]-x0,bt[0][1]-y0,bt[-1][0]-x0+32,bt[-1][1]-y0+32]==p.box_of(lt,shape=(150,650)) if bt else None,'true_full_background_candidates':len([c for c in gt if p.overlaps(c,(1060,24,1510,174))]),'true_target_changed_pixels':bool(lt),'clock_ticks_so_far':ticks[0]})
                if lt:
                    rel=p.box_of(lt,shape=(150,650));absr=p.clipped_roi_png_rect(rel,(0,0,w,h));pic=ownpx[absr[1]:absr[3],absr[0]:absr[2]];raw=ocr_own(pic,(0,0,pic.shape[1],pic.shape[0]),D,'own-target-change-');raw['vocab']=p.target_score(raw['text'],allowed);raw['roi_abs']=[x0+absr[0],y0+absr[1],x0+absr[2],y0+absr[3]];raw['expected_after_change']=allowed[phase[0]%4];raw['matches_expected']=raw['vocab']['raw']==raw['expected_after_change'];row['OCR_direct']=raw
                events.append({'i':i,'tick_local_count':ticks[0],'target_local_changed':bool(lt),'full_tiles':len(gt),'bg_count':len([c for c in gt if p.overlaps(c,(1060,24,1510,174))])})
            prev=frame.copy();oldpx=ownpx.copy()
            # Changing target widget after each observed frame; one actual phase switch per poll used for completeness of downstream event scoring.
            phase[0]+=1;pl=phase[0]%4;txt=allowed[pl];colors=['#f6df7a','#f6df7a','#65b0ff','#b4e5af'];label.configure(text=txt,bg=colors[pl],fg='#131c2b');waiting()
            # The last captured frame returns on next pass; preserve capture-phase mapping. No waiting for external app.
            if i%3==2:time.sleep(.032)
        return 0
    except Exception as ex:
        err.append(traceback.format_exc()[-1600:]);return 2
    finally:
        try:source.close()
        except Exception:pass
        for z in (clk,r):
            try:z.destroy()
            except Exception:pass
        (E/'attention-live.json').write_text(json.dumps({'schema':'herness.attention.live.r2','scope':'Genuine DXGI RGB diffs on own target-only capture and full desktop memory, ticking own clock Tk; actual native OCR only when own-target actual DXGI pixels change. No external application pixels saved.','target_rect_half_open':list(rr),'tool_formula':'B=full RGB delta restricted at aligned target rect; C=aligned target mask with known background tick region rejected; unknown cells retained as uncertain only, not OCR; no semantic predictions from background.','measurement_method':'Full tile diff over 60x34 cells, targeted diff over650x150 of the same previous/current DXGI arrays. B full-domain filter output corners last32 cells compared to independently computed local changed-mask representative outer bound, not exact rectangle equality claim. C target label aligned32 may include outside border/cells; closed background known mask excludes only if tile entirely there, unresolved overlap remains unknown. Native OCR only on actual locally changed own pixels (not all policy tiles independently invoked). Actual Tesseract times per own event are downstream costs after a target call because B/C share same pixel delta; separate A/B/C OCR count deduced from candidate scan counts only, README explicitly discloses before deduplication.','timing_excludes':['UI settle before each capture','pre-OCR initial handling/crop/first process startup','Native OCR invocation includes process launch and stdout collection'],'rows':rows,'event_rows':events,'textexamples':{'phase_after_capture':phase[0]%4},'errors':err,'ticks_at_end':ticks[0]},ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('finished',len(rows),'rows',len(events),'events',len(err),'errors',err[:1])
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);raise SystemExit(main(ap.parse_args().output))
