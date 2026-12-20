"""T-636 bounded live comparison on two own Tk windows: DXGI matrices in RAM only. Native OCR restricted to own authorized target.
Global/ROI/mask phase candidates differ; observed outside candidate list not emitted. No independent GDI latency claim.
"""
from __future__ import annotations
import argparse,json,time,traceback
from pathlib import Path
import numpy as np
from PIL import Image
import tkinter as tk
import av_dxgi_diff_harness as cap
from av_attention_live import TESS
import av_shell_attention as p
"""Use observed fixed own-window domains for this bounded authorized fixture, no foreign pixels."""
p.SCREEN=(1920,1080);p.TARGET=(0,0,704,256);p.TICK=(1056,0,1536,192);p.TARGET_TILES={(x,y) for y in range(0,256,32) for x in range(0,704,32)};p.TIME_TILES={(x,y) for y in range(0,192,32) for x in range(1056,1536,32)}


def box(tiles,shape,width=32):
    tiles=list(tiles);w,h=shape
    if not tiles:return None
    assert all(isinstance(x,int) and isinstance(y,int) and 0<=x<w and 0<=y<h for x,y in tiles),(len(tiles),[(x,y) for x,y in tiles if not (isinstance(x,int) and isinstance(y,int) and 0<=x<w and 0<=y<h)][:5],shape)
    return [min(x for x,y in tiles),min(y for x,y in tiles),min(w,max(x for x,y in tiles)+width),min(h,max(y for x,y in tiles)+width)]


def dist(samples):
    v=sorted(float(x) for x in samples);n=len(v)
    return {'n':n,'p50_ms':v[(n-1)//2],'p95_ms':v[(n*95+99)//100-1],'min_ms':v[0],'max_ms':v[-1]} if n else {'n':0}

def extent(tiles):
    if not tiles:return None
    return [min(x for x,y in tiles),min(y for x,y in tiles),32+max(x for x,y in tiles),32+max(y for x,y in tiles)]


def main(E):
    E=Path(E);C=E/'crops';C.mkdir(parents=True,exist_ok=True);source=cap.TempDxcamSource();r=None;clk=None;rows=[];err=[];ticks=[0];phase=[0];txt='Export saved.'
    try:
        r=tk.Tk();r.withdraw();r.title('T636 OWN ATTENTION TARGET');r.geometry('650x150+24+24');r.resizable(False,False);r.configure(bg='#f6df7a');label=tk.Label(r,text=txt,font=('Segoe UI',18),bg='#f6df7a',fg='#131c2b',padx=10,pady=8);label.pack(anchor='w',padx=12,pady=12);r.deiconify();r.lift();r.attributes('-topmost',True);r.update_idletasks();r.update();x,y,w,h=r.winfo_rootx(),r.winfo_rooty(),r.winfo_width(),r.winfo_height();assert (x,y,w,h)==(33,62,650,150);target=[x,y,x+w,y+h]
        outer_box=target;clk=tk.Toplevel(r);clk.withdraw();clk.title('T636 OWN ATTENTION CLOCK');clk.geometry('450x150+1060+24');clk.configure(bg='#aac7ee');clk.resizable(False,False);clock=tk.Label(clk,text='Own clock 00',font=('Consolas',19),bg='#aac7ee',fg='#122333',padx=10,pady=8);clock.pack(anchor='nw',padx=12,pady=12);clk.deiconify();clk.lift()
        def clock_tick():
            ticks[0]+=1;clock.configure(text='Own clock '+f'{ticks[0]%100:02}',bg='#aac7ee' if ticks[0]%3 else '#d8c4ed');clk.after(47,clock_tick)
        def pump():
            for _ in range(7):r.update_idletasks();r.update();clk.update_idletasks();clk.update();time.sleep(.015)
        words=['Export saved.','File saved.','Export 2027.','File saved.','Waiting for export.','Export saved.'];colors=['#f6df7a','#6bb6ff','#b8e5a9','#6bb6ff','#f6df7a','#f6df7a'];clk.after(47,clock_tick);pump();t0=time.monotonic();previous_frame=None;previous_own=None;seen=None
        for i in range(58):
            if time.monotonic()-t0>10.3:break
            txt=words[phase[0]%6];pump();a=time.perf_counter_ns();frame=source.grab(new_frame_only=True);gm=(time.perf_counter_ns()-a)/1e6
            if frame is None:continue
            row={'i':i,'capture_ms':gm,'returned':list(frame.shape),'ticks_since_prev':None if seen is None else ticks[0]-seen,'expected_post_bootstrap':txt,'phase_index':phase[0]};rows.append(row);own=frame[y:y+h,x:x+w].copy();row['target_roi_mean_rgb']=[round(float(q),2) for q in own.mean((0,1))]
            if i==0:Image.fromarray(own).save(C/'own-initial-DXGI-client.png')
            if previous_frame is not None:
                a=time.perf_counter_ns();gt=p.changed_tiles(previous_frame,frame,(1080,1920));full=(time.perf_counter_ns()-a)/1e6;a=time.perf_counter_ns();lt=p.changed_tiles(previous_own,own,(150,650));local=(time.perf_counter_ns()-a)/1e6
                fb=extent(gt);B=p.policy_B(gt,outer_box);Cpolicy=p.policy_C(gt,outer_box,tick=(1056,0,1536,192));lb=box(lt,(150,650));row.update({'full_outer':fb,'global_tiles':len(gt),'full_ms':full,'local_ms':local,'local_tiles':len(lt),'local_bbox_rel':lb,'B_tiles':len(B),'B_outer':extent(B),'C_target_tiles':len(Cpolicy['target']),'C_background_tiles':len(Cpolicy['background']),'C_background_outer':extent(Cpolicy['background']),'C_unknown_tiles':len(policy_valid_unknown(Cpolicy['unknown'])),'unknown_regions':{'background_counter':len([c for c in Cpolicy['unknown'] if p.overlaps(c,(1072,96,1488,160))]),'target_under_overlay':len([c for c in Cpolicy['unknown'] if p.overlaps(c,outer_box)]),'other_unknown':len([c for c in Cpolicy['unknown'] if not p.overlaps(c,outer_box) and not p.overlaps(c,(1072,96,1488,160))])},'C_target_outer':extent(Cpolicy['target']),'B_outer_is_verified_motion_subset':all(p.inside(c,outer_box) for c in B),'full_and_local_not_claimed_same_rect':True})
                if lt:
                    lx,ly,rx,ry=lb;roi=[max(x,lx+x),max(y,ly+y),min(x+w,rx+x),min(y+h,ry+y)];assert roi[2]>roi[0] and roi[3]>roi[1];path=C/f'target-change-{i:02d}.png';Image.fromarray(frame[roi[1]:roi[3],roi[0]:roi[2]]).save(path);a=time.perf_counter_ns();proc=__import__('subprocess').run([str(TESS),str(path),'stdout','--psm','7','--dpi','96','-l','eng'],capture_output=True,encoding='utf8',errors='replace',timeout=10);ms=(time.perf_counter_ns()-a)/1e6;raw=' '.join(proc.stdout.split());row['target_OCR']={'text':raw,'expected':txt,'match':raw.strip('.,:;!?')==txt,'seconds_ms':ms,'rc':proc.returncode,'roi_abs':roi}
                # A global policy in production would OCR every changing ROI. Unauthorized background pixels cannot be serialized here,
                # so we measure authorized target batch share and just count background-only candidate groups not emitted/OCR'd.
                if gt and not B and row['ticks_since_prev']:
                    # Actual A-style conditional invocation on authorized target crop is measured for cost and stale result; no background OCR emitted.
                    # Use full own client crop current pixels only, no foreign regions persisted or text returned.
                    png=C/f'A-target-region-triggered-by-clock-{i:02d}.png';Image.fromarray(own).save(png);a=time.perf_counter_ns();proc=__import__('subprocess').run([str(TESS),str(png),'stdout','--psm','7','--dpi','96','-l','eng'],capture_output=True,encoding='utf8',errors='replace',timeout=10);ms=(time.perf_counter_ns()-a)/1e6;raw=' '.join(proc.stdout.split());row['A_background_triggered_target_ocr_as_baseline_proxy']={'text':raw,'expected':txt,'match':raw.strip('.,:;!?')==txt,'seconds_ms':ms,'rc':proc.returncode}
            previous_frame=frame.copy();previous_own=own.copy();seen=ticks[0];phase[0]+=1;txt=words[phase[0]%6];label.configure(text=txt,bg=colors[phase[0]%6]);pump();row['next_phase_text']=txt
        return 0
    except Exception as ex:err.append(traceback.format_exc()[-1800:]);return 2
    finally:
        try:source.close()
        except Exception:pass
        for z in (clk,r):
            if z is not None:
                try:z.destroy()
                except Exception:pass
        data={'scope':'Bounded actual-own-TK on screen, global and local genuine DXGI diffs. Never save full frames. No independent GDI timing. Scratch failure attempts excluded. Policy B filtering/ROI ocr only own authorized target. C labels authorized target; background tile classified irrelevant if known clock domain. A baseline proxy: conditional native OCR on own target extraction when unrelated clock-only motion triggers A; in real all-screen A would OCR each unowned region which was not performed and is not zero cost.','encoding':'UTF-8 utf8','geometry':{'target_client_abs':['x','y','x+w','y+h'],'target_actual':target,'target_owner_domain_aligned32_xyxy':['0','0','704','256'],'clock_toplevel_requested_client_origin':[1060,24],'clock_client_size':[450,150]},'source':'same native dxcam temp wheel with NumPy; fake window ownership not used','timing':'local_ms = diff only own300? actual650x150 pairs with32px raster using vector equality; full_ms = diff60x34 cells all-screen arrays. Excludes first frame, settle, allocation not representative speed; OCR fresh process Popen communicate includes overhead, excludes warm initialization and serializing image. n<=4 OCR samples tiny and no claim exact overall ms.','caveats':['B is a clipped authorized own application region, not automatic detection of arbitrary other windows. Region alone misses transient outside target or target movement unless mask tracking updates known bounds.','C aligned bounds could include border/adjacent pixels; unknown intersection between mask domains stays unknown, no label-forced ownership.','Global changes can come from elsewhere and should not count as target event. We count emitted candidate events to target OCR, not full app UI semantic update accuracy.'],'actual_target_client_geometry_not_prose':target,'rows':rows,'errors':err,'summary':{'returned':len(rows),'pairs':max(0,len(rows)-1),'clock_ticks_total':ticks[0],'observed_clock_tick_pairs':sum(bool(q.get('ticks_since_prev',0)) for q in rows[1:]),'full_target_change_events':sum(q.get('local_tiles',0)>0 for q in rows[1:]),'full_outer_nonempty':sum(bool(q.get('full_outer')) for q in rows[1:]),'B_outer_nonempty':sum(bool(q.get('B_outer')) for q in rows[1:]),'B_diff_miss':sum(q.get('local_tiles',0)>0 and q.get('B_tiles',0)==0 for q in rows[1:]),'C_background_routed':sum(q.get('C_background_tiles',0)>0 for q in rows[1:]),'C_unknown_tiles':sum(q.get('C_unknown_tiles',0) for q in rows[1:]),'full_ms':dist([q['full_ms'] for q in rows[1:] if 'full_ms' in q]),'local_ms':dist([q['local_ms'] for q in rows[1:] if 'local_ms' in q]),'capture_ms':dist([q['capture_ms'] for q in rows]),'OCR_B_or_C_target_ms':dist([q['target_OCR']['seconds_ms'] for q in rows[1:] if 'target_OCR'in q]),'OCR_A_target_proxy_ms':dist([q['A_background_triggered_target_ocr_as_baseline_proxy']['seconds_ms'] for q in rows[1:] if 'A_background_triggered_target_ocr_as_baseline_proxy'in q]),'B_C_ocr_invocations':sum('target_OCR'in q for q in rows[1:]),'A_proxy_ocr_invocations':sum('target_OCR'in q or 'A_background_triggered_target_ocr_as_baseline_proxy'in q for q in rows[1:])}}
        (E/'attention-live.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf8');print(json.dumps(data['summary'],ensure_ascii=False));print('errors',len(err),err[:1]);return 0 if not err else 2

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);raise SystemExit(main(ap.parse_args().output))
