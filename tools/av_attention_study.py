"""T-636 self-contained bounded observation: separate own target and own clock. All full screen arrays in RAM only.
This study uses own window PNGs solely for its target (not an independent screenshot of desktop). Three policy candidate plans share real DXGI delta.
"""
from __future__ import annotations
import argparse,time,traceback,json,ctypes
from ctypes import wintypes
from pathlib import Path
import numpy as np
from PIL import Image
import tkinter as tk
import av_shell_attention as policy
import av_dxgi_diff_harness as capture
import av_ocr_ui_probe as own
from av_ocr_robust import wilson
from av_attention_runner import configure_state


def outer(tiles,shape,tile=32):
    tiles=list(tiles);w,h=shape
    if not tiles:return None
    if not all(isinstance(a,int) and isinstance(b,int) and not isinstance(a,bool) and not isinstance(b,bool) and a>=0 and b>=0 and a%tile==0 and b%tile==0 and a<w and b<h for a,b in tiles):raise ValueError('invalid tile origins '+repr(tiles[:3])+' shape '+repr(shape))
    return [min(x for x,y in tiles),min(y for x,y in tiles),min(w,max(x for x,y in tiles)+tile),min(h,max(y for x,y in tiles)+tile)]


def timing(a):
    if not a:return {'n':0,'p50_ms':None,'p95_ms':None,'max_ms':None}
    b=sorted(a);n=len(b);return {'n':n,'p50_ms':b[(n-1)//2],'p95_ms':b[(n*95+99)//100-1],'max_ms':b[-1]}


def live_call(png,cropdir,name):
    """Fresh native tesseract per authorized own source crop, includes process invocation/stdout, no engine warm cache claim."""
    import av_attention_live as native
    return native.ocr_own(png,(0,0,png.shape[1],png.shape[0]),cropdir,name)


def main(out):
    e=Path(out);c=e/'crops';c.mkdir(parents=True,exist_ok=True);configure_state();src=capture.TempDxcamSource();r=tk.Tk();r.withdraw();r.title('T636 self-owned attention target');r.geometry('650x150+24+24');r.resizable(False,False);r.configure(bg='#f6df7a');txt=tk.Label(r,text='Export saved.',font=('Segoe UI',18),fg='#131c2b',bg='#f6df7a',padx=10,pady=8);txt.pack(anchor='w',padx=12,pady=12);r.deiconify();r.lift();r.attributes('-topmost',True);r.update_idletasks();r.update();x0,y0=r.winfo_rootx(),r.winfo_rooty();w,h=r.winfo_width(),r.winfo_height();box=(x0,y0,x0+w,y0+h);assert w==650 and h==150
    clk=tk.Toplevel(r);clk.withdraw();clk.title('T636 self-owned background clock');clk.geometry('450x150+1060+24');clk.resizable(False,False);clk.configure(bg='#a9caef');clocktext=tk.Label(clk,text='Own clock 00',font=('Consolas',19),bg='#a9caef',fg='#102133',padx=10,pady=8);clocktext.pack(anchor='nw',padx=12,pady=12);clk.deiconify();clk.lift();tick=tk.Label(clk,text='',font=('Consolas',10),bg='#112233',fg='#112233',padx=1,pady=1);tick.place(x=30,y=51);ticks=[0];prev=None;prevown=None;rows=[];err=[];phase=[0];wall=time.perf_counter_ns();allowed=['Export saved.','Export saved, 2027','Waiting for export...','Export saved.'];budget=13.3
    def tick_run():
        ticks[0]+=1;clocktext.configure(text='Own clock '+f'{ticks[0]%100:02}');tick.place(x=30+7*(ticks[0]%2),y=51);tick.lift();clk.after(37,tick_run)
    def pump():
        for j in range(10):r.update_idletasks();r.update();clk.update_idletasks();clk.update();time.sleep(.014)
    result={'scope':'Initializing own fixture, no measured captures yet.'};clk.after(37,tick_run)
    try:
        for i in range(70):
            if (time.perf_counter_ns()-wall)/1e9>budget:break
            r.update_idletasks();r.update();clk.update_idletasks();clk.update();time.sleep(.017)
            a=time.perf_counter_ns();f=src.grab(new_frame_only=True);cap=(time.perf_counter_ns()-a)/1e6;row={'i':i,'returned':f is not None,'capture_ms':cap};rows.append(row)
            if f is None:time.sleep(.01);continue
            ownpx=f[y0:y0+h,x0:x0+w].copy();row.update({'own_dxgi_rgb_mean':[round(float(v),3) for v in ownpx.mean((0,1))],'intended_phase':allowed[phase[0]%4],'phase_index':phase[0]%4,'ticks_before':ticks[0],'own_region_shape':list(ownpx.shape)})
            if i==0:Image.fromarray(ownpx).save(c/'own-DXGI-initial.png')
            if prev is not None:
                a=time.perf_counter_ns();gt=policy.changed_tiles(prev,f,(1080,1920));fullms=(time.perf_counter_ns()-a)/1e6;a=time.perf_counter_ns();lt=policy.changed_tiles(prevown,ownpx,(150,650));localms=(time.perf_counter_ns()-a)/1e6
                inner=(x0//32*32,y0//32*32,((x0+w)//32+1)*32,((y0+h)//32+1)*32);clock_roi=(1056,0,1536,192);b=policy.policy_B(gt,target=box);pc=policy.policy_C(gt,target=inner,tick=clock_roi,known_fallback=inner);localbox=outer(lt,(150,650));global_local_box=outer([k for k in b if k[0]>=x0 and k[1]>=y0 and k[0]<x0+w and k[1]<y0+h],(1080,1920));bgrect=outer(pc['background'],(1080,1920));targetcells=outer(pc['target'],(1080,1920));row.update({'full_outer':outer(gt,(1080,1920)),'global_tiles':len(gt),'full_ms':fullms,'local_tiles':len(lt),'local_bbox_client':localbox,'local_ms':localms,'B_filter_cells':len(b),'B_first_cell':b[0] if b else None,'B_full_outer':outer(b,(1080,1920)),'C_aligned_target_cells':len(pc['target']),'C_background_cells':len(pc['background']),'C_unknown_cells':len(pc['unknown']),'C_outer':targetcells,'C_bg_outer':bgrect,'ticks_now':ticks[0],'true_bg_changed_domain_boxes_full':len([k for k in gt if x0+800<=k[0]<x0+1000 and y0<=k[1]<y0+120])})
                if lt:
                    localabs=policy.clipped_roi_png_rect(localbox,(0,0,w,h));crop=ownpx[localabs[1]:localabs[3],localabs[0]:localabs[2]];native=live_call(crop,c,'own-change-');native['phase_expected']=allowed[phase[0]%4];native['normalized']=policy.normalize_text(native['text']).strip('.,:;!?|');native['exact_expected_normalized']=native['normalized']==native['phase_expected'];native['client_roi']=localabs;native['abs_roi']=[localabs[0]+x0,localabs[1]+y0,localabs[2]+x0,localabs[3]+y0];row['target_downstream']=native
                row['target_visible_dxgi_pixel_change']=bool(lt);row['independent_own_direct_http_cachednotused']=True
            prev=f.copy();prevown=ownpx.copy();phase[0]+=1;colors=['#f6df7a','#f6df7a','#65b0ff','#b4e5af'];pt=phase[0]%4;txt.configure(text=allowed[pt],bg=colors[pt]);pump()
        result={'schema':'herness.attention.live.r3','scope':'Real own two-Tk-window fixture; observation in RAM only. OCR only actual target changed component, own region crop saved. No independent GDI/PrintWindow latency claim or real-app OCR accuracy claim.','target_rect':box,'unused_domain_margin_tile_rect':[0,0,704,256],'clock_rect':[1060,24,1510,174],'clock_tick_region_for_lossy_tile_policy':clock_roi,'cells':'32px inclusive whole changed cell; outer is bounding envelope not pixel mask. C target mask uses known static authorized rectangle; no border issue on this all-contains filter. For the real window actual outer rect [33,62,683,212] is smaller than client rect, so PNG crop is clipped afterwards to client; full-array policy uses exact known authorized rect independently. Overrun unknown ownership is not triggered by these two windows.','rows':rows,'ticks_at_end':ticks[0],'errors':err,'timestamp':'2026-12-20T08:07:00+03:00 approximation only not used for duration'};return 0
    except Exception as ex:err.append(traceback.format_exc()[-1400:]);return 2
    finally:
        try:src.close()
        except Exception:pass
        for q in (clk,r):
            try:q.destroy()
            except Exception:pass
        if not result.get('rows'):result.update({'rows':rows,'errors':err,'ticks_at_end':ticks[0],'target_rect':list(box)});(e/'attention-live.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('done',len(rows),'OCR',[(q['i'],q.get('target_downstream',{}).get('text'),q.get('target_downstream',{}).get('ms')) for q in rows if q.get('target_downstream')],err[-1:])

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);raise SystemExit(main(ap.parse_args().output))
