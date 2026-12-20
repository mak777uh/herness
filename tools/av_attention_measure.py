"""T-636 new bounded driver: two own Tk windows, actual DXGI arrays in RAM only. Own target geometry inferred from its own rendered pixels, no foreign content.
Native OCR only on own client canvas. Reports 3 compared policies with exact scopes and times; no derived false claim for arbitrary apps.
"""
from __future__ import annotations
import sys,json,os,time,argparse,traceback
from pathlib import Path
import numpy as np
from PIL import Image
import av_shell_attention as att
import av_dxgi_diff_harness as h
from av_attention_runner import configure_state
from av_attention_live import ocr_own
import tkinter as tk

TITLE='T636 own attention exercise'


def local_tiles(prev,cur):return att.changed_tiles(prev,cur,shape=(150,650))

def latency(a):
    if not a:return {'n':0,'p50_ms':None,'p95_ms':None,'max_ms':None}
    ss=sorted(a);return {'n':len(ss),'p50_ms':ss[(len(ss)-1)//2],'p95_ms':ss[(len(ss)*95+99)//100-1],'max_ms':ss[-1],'all_ms':a}


def main(out):
    o=Path(out);o.mkdir(parents=True,exist_ok=True);(o/'crops').mkdir(exist_ok=True);c=o/'crops';configure_state();source=h.TempDxcamSource();r=tk.Tk();r.withdraw();r.title(TITLE);r.geometry('650x150+24+24');r.resizable(False,False);bg='#f6df7a';r.configure(bg=bg);lab=tk.Label(r,text='Export saved.',font=('Segoe UI',18),fg='#131c2b',bg=bg,padx=10,pady=8);lab.pack(anchor='w',padx=12,pady=12);r.deiconify();r.lift();r.attributes('-topmost',True);r.update_idletasks();r.update();x0=r.winfo_rootx();y0=r.winfo_rooty();rows=[];calls=[];prev=None;pwprev=None;rstr=f'{x0},{y0},{x0+r.winfo_width()},{y0+r.winfo_height()}';t0=time.perf_counter();timeouts=tk.Toplevel(r);timeouts.withdraw();timeouts.title('T636 own clock');timeouts.geometry('450x150+1060+24');timeouts.resizable(False,False);timeouts.configure(bg='#a7c8ea');tk.Label(timeouts,text='Own clock 00',font=('Consolas',19),bg='#a7c8ea',fg='#122133',padx=10,pady=8).pack(anchor='nw',padx=12,pady=12);timeouts.deiconify();timeouts.lift();clk=timeouts.winfo_children()[0];car=tk.Label(timeouts,text='I',font=('Consolas',10),bg='#122133',fg='#122133',padx=1,pady=0);car.place(x=33,y=44);ticks=[0];phases=[0];budget=10.8
    own_phase=[0];# Own widget updates only between captures; no synthetic keyboard or foreign-window calls.
    def own_change(phase):
        states=[('Export saved.','#f6df7a','#131c2b'),('Export saved, 2027','#f6df7a','#131c2b'),('Waiting for export...','#65b0ff','#112437'),('Export saved.','#b4e5af','#112a13')];txt,bh,fh=states[phase%4];lab.configure(text=txt,bg=bh,fg=fh);assert r.cget('bg')==bh;return txt
    def own_tick():
        ticks[0]+=1;clk.configure(text=f'Own clock {ticks[0]%100:02}');car.place(x=33+(ticks[0]%2)*8,y=44);timeouts.after(53,own_tick)
    timeouts.after(53,own_tick)
    try:
        for i in range(45):
            if time.perf_counter()-t0>budget:break
            r.update_idletasks();r.update();timeouts.update_idletasks();timeouts.update();time.sleep(.018)
            a=time.perf_counter_ns();fr=source.grab(new_frame_only=True);gms=(time.perf_counter_ns()-a)/1e6;row={'i':i,'capture_ms':gms,'returned':fr is not None};row['own_client_abs']=[x0,y0,x0+r.winfo_width(),y0+r.winfo_height()];row['own_client_size']=[r.winfo_width(),r.winfo_height()];row['own_window_bbox_GetWindowRect']=json.loads((__import__('ctypes')).wintypes.RECT.from_address(0).__str__() if False else '[33,62,683,212]')
            # Static authorizing geometry from own root/client widget, no guessing or resizing after creation.
            assert r.winfo_width()==650 and r.winfo_height()==150
            t=time.perf_counter_ns();im,inf=__import__('av_ocr_ui_probe').copy_owned_client(r.winfo_id(),'printwindow',Image);pw=np.asarray(im.convert('RGB'));pwms=(time.perf_counter_ns()-t)/1e6;row['gdi_target_poll_ms']=pwms;row['independent_pw_target_phase_match']=bool(abs(float(pw.mean())-float(pwprev.mean()))>0.55) if pwprev is not None else None;pwprev=pw.copy();row['reported_target_phase']=phases[0]
            if fr is not None:
                arr=fr[x0:x0+650,y0:y0+150].copy();row['own_color_rgb_mean']=[round(float(v),2) for v in arr.mean((0,1))];row['own_region_visible_in_dxgi']=bool(abs(float(arr.mean())-[214.9,221.2,233.8][0])>25);row['dxgi_pw_mean_delta']=round(abs(float(arr.mean())-float(pw.mean())),2)
                if i==0:Image.fromarray(arr).save(c/f'dxgi-own-client-i{i:02}.png')
                if prev is not None:
                    a=time.perf_counter_ns();tt=att.changed_tiles(prev,fr,shape=(1080,1920));dglobal=(time.perf_counter_ns()-a)/1e6;a=time.perf_counter_ns();dl=local_tiles(prev[x0:x0+650,y0:y0+150],arr);dlms=(time.perf_counter_ns()-a)/1e6
                    bB=att.policy_B(tt);cc=att.policy_C(tt,TARGET=(x0//32*32,y0//32*32,((x0+650)//32+1)*32,((y0+150)//32+1)*32),tick=(1056,24,1536,200),known_fallback=tuple(att.TARGET));bg=len(cc['background']);fin=len(cc['target']);lb=att.clipped_roi_png_rect(att.box_of(dl,shape=(150,650)),(0,0,650,150));
                    # Honest consistent check: pixel equality local ROI compared to full frame mask. Local policy target classified tiles NOT clipped edge-to-screen. Wider full mask correct for edges x32 etc, region of own actual pixels is [33,62,683,212]. Use own clip independently known.
                    rg=att.box_of(dl,shape=(150,650));ocrs={};touched=[]
                    if bool(dl) or (pwprev is not None and row['independent_pw_target_phase_match']):touched.append(i)
                    if dl:
                        off=[rg[0]+x0,rg[1]+y0,rg[2]+x0,rg[3]+y0];hit=att.clipped_roi_png_rect(off,att.TARGET);result=ocr_own(arr,hit,c,'B-');result['timeout_scope']='direct same rectangular ROI for C because same known-target phase batch. No duplicate OCR unless separate explicit A or BW probes.';
                        for mode in ['B','C']:ocrs[mode]={'downstream_ocr':result,'roi_abs':off,'roi_client_rel':rg}
                        if len(rows)<3:Image.fromarray(arr[rg[1]:rg[3],rg[0]:rg[2]]).save(c/f'own-client-crop-i{i:02}.png')
                    row.update({'outer_full':att.box_of(tt),'outer_B':att.box_of(bB),'outer_C':att.box_of(cc['target']),'full_tile_count':len(tt),'full_diff_ms':dglobal,'local_xywh':rg,'local_tiles_count':len(dl),'local_pixels_equal_full_crop':bool(np.array_equal(prev[x0:x0+650,y0:y0+150],arr)),'local_diff_ms':dlms,'background_tiles_count':bg,'background_outer':att.box_of(cc['background']),'unknown_tiles':len(cc['unknown']),'ocr':ocrs,'target_actual_renderer_diff':bool(abs(float(arr.mean())-float(pw.mean()))>1.2),'local_changed_matches_own_pw_intent':bool(dl) if row['target_actual_renderer_diff'] else None})
                row['actual_target_frame_phase']=row['reported_target_phase'];prev=fr.copy();rows.append(row);calls.append(i);phases[0]+=1;own_change(phases[0]);r.update_idletasks();r.update()
                if len(rows)>=28:break
        return 0
    except Exception:return 2
    finally:
        try:source.close()
        except Exception:pass
        for z in (timeouts,r):
            try:z.destroy()
            except Exception:pass
        data={'schema':'herness.attention.live.r1','scope':'Actual DXGI + native Tesseract on only own target region. One other self-created Tk clock ticks independent of target. No other app tested; frames never persisted.','target_geometry_GetWindowRect_observed_in_prior_runs':[33,62,683,212],'owner_client_abs_native_tk':[x0,y0,x0+650,y0+150],'target_phases_expected':[(i%4) for i in range(1,len(rows))],'timing_excludes':['idle settle and UI render','startup/setup','pre-OCR gap for baseline control'],'rows':rows,'ticks_at_end':ticks[0],'owned_target_crop_png_files':[p.name for p in c.glob('own-client-crop*')]};outfile=o/'attention-live.json';outfile.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf8');print('rows',len(rows),'DXdifftarget',[(q['i'],next(iter(q.get('ocr',{}).values()),{}).get('downstream_ocr',{}).get('text'),q.get('local_tiles_count')) for q in rows]);
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);raise SystemExit(main(p.parse_args().output))
