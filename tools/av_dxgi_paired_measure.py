"""T-629 same-process actual own Tk runs. It retains no full-screen frames on disk and does not interpret general desktop data.
Uses only explicitly declared own rectangle for crop provenance. Prints and saves numerical metrics, no screen strings/pixel bytes from outside own widget.
"""
from __future__ import annotations
import sys,os,time,json,traceback,math,statistics,argparse
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
import av_dxgi_capture as cap
import av_ocr_ui_probe as own


def mean_tuple(frame,rect):
    x1,y1,x2,y2=rect;return [round(float(v),3) for v in frame[y1:y2,x1:x2].mean(axis=(0,1))]


def main(out):
    from PIL import Image
    import tkinter as tk
    # Actual public 0.3.0 adapter without display keyword (get previous API version correct).
    import av_dxgi_diff_harness as h
    import dxcam,inspect
    print('DXAPI',str(inspect.signature(dxcam.create)),flush=True)
    src=h.TempDxcamSource();calls=[];rows=[];frames=[];log=[];wall=time.perf_counter_ns();root=None;label_txt='Export saved. Invoice 2026.';frozen=None
    # Set a distinct known own-window colour at runtime (not saved full screen). Ensures own contrast against noisy desktop.
    root=tk.Tk();root.withdraw();root.title('T-629 OWN DXGI DIFF');root.geometry('650x150+24+24');root.resizable(False,False);root.configure(bg='#f6df7a')
    try:
        label=tk.Label(root,text=label_txt,font=('Segoe UI',18),bg='#f6df7a',fg='#111827',padx=8,pady=7);label.pack(anchor='w',padx=10,pady=8)
        # Own controlled, otherwise unused physical coordinate; if foreign/unexpected foreground, do not display/manipulate its content.
        root.update_idletasks();root.attributes('-topmost',1);root.deiconify();root.lift();root.focus_set()
        created=time.perf_counter()
        for _ in range(6):root.update_idletasks();root.update();time.sleep(.04)
        g=cap.own_layout(root.winfo_id());assert g['x']>=0 and g['y']>=0 and g['x']+g['w']<=1920 and g['y']+g['h']<=1080;g['label_txt_expected']=label_txt;g['pid']=os.getpid();g['client_size']=[root.winfo_width(),root.winfo_height()];g['client_origin']=[root.winfo_rootx(),root.winfo_rooty()];g['own_screen_roi_xyxy']=[g['x'],g['y'],g['x']+g['w'],g['y']+g['h']]
        prev_dx=None;prev_pw=None;observed=None;control_state='initial';t0=time.perf_counter_ns()
        for j in range(14):
            stamp=time.perf_counter_ns()
            # Measure public dxcam grab only; next calls occur at bounded interval. Do not make claims about why a frame was unavailable.
            g0=time.perf_counter_ns();f=src.grab(new_frame_only=True);gm=(time.perf_counter_ns()-g0)/1e6;log.append({'phase':'capture_dx','frame':len(frames),'i':j,'at_ms':(stamp-wall)/1e6,'ms':gm})
            # Next PrintWindow sample own HWND, actual pixels never cross-visible to other processes or printed.
            p0=time.perf_counter_ns();pic,meta=own.copy_owned_client(root.winfo_id(),'printwindow',Image);pm=(time.perf_counter_ns()-p0)/1e6;assert pic is not None and meta.get('returned');pw=np.asarray(pic.convert('RGB'))
            if pw.ndim==4:pw=pw[0]
            log.append({'phase':'capture_pw','pw_count':len(rows),'i':j,'at_ms':(time.perf_counter_ns()-wall)/1e6,'ms':pm})
            if pw[10:110,10:390].mean(axis=(0,1))[0]<=0 and pw[10:110,10:390].mean(axis=(0,1))[1]<=0:raise RuntimeError('own capture black/unexpected content')
            if f is not None:
                dx=np.asarray(f);assert dx.shape==(1080,1920,3) and dx.dtype==np.uint8
                own_region=mean_tuple(dx,g['own_screen_roi_xyxy']);pw_region=[round(float(v),3) for v in pw[:g['h'],:g['w']].mean(axis=(0,1))];
                # Compare our desktop region with PrintWindow regions without saving desktop full image. Pre/post expected luminance increase; proves own painted content visible in RAM. Not a universal binding proof if coincident other windows.
                row={'frame':len(frames),'poll':j,'at_ms':(stamp-wall)/1e6,'nonnull_fresh':True,'shape':list(dx.shape),'own_rect_dxgi_mean_rgb_screen_view':own_region,'pw_whole_mean_rgb':pw_region,'pw_shape':list(pw.shape),'reported_label_text_after_update':label_txt,'dxgi_latest_ticks':int(src.cam.latest_frame_ticks or 0)};
                if prev_dx is not None:
                    ds=time.perf_counter_ns();boxes=cap.tile_diff(prev_dx,dx,32);dt=(time.perf_counter_ns()-ds)/1e6;outer=cap.union_box(boxes);row.update({'changed_region_full':outer,'dxgi_changed_tiles_rects':boxes,'dxgi_diff_ms':dt});calls.append(dt)
                row['capture_ms']=gm;row['same_pixels_as_prev_dxgi']=bool(np.array_equal(prev_dx,dx)) if prev_dx is not None else None
                frozen=dx.copy();prev_dx=dx.copy();frames.append(row)
                if len(frames)<=3:Image.fromarray(dx[g['y']:g['y']+g['h'],g['x']:g['x']+g['w']]).save(out/f'dxgi-own-crop-{len(frames)-1}.png')
            if prev_pw is not None:
                pd0=time.perf_counter_ns();pbox=cap.tile_diff(prev_pw,pw,32);pdt=(time.perf_counter_ns()-pd0)/1e6;union=cap.union_box(pbox)
                # List stored only on polling context not actual frame array; match per captured sample via nearest timestamp known here.
                last=next((q for q in reversed(frames) if q['poll']<=j),None)
                if last is not None and last.get('_pw_assigned') is None and j>=last['poll'] and last.get('pw_changed_rects') is None:
                    last['pw_region_abs']=None if union is None else [union[0]+g['client_origin'][0],union[1]+g['client_origin'][1],union[2]+g['client_origin'][0],union[3]+g['client_origin'][1]];last['pw_changed_tiles_rects']=pbox;last['_pw_assigned']=j;last['pw_diff_ms']=pdt;last['pw_frame_shape']=list(pw.shape);last['pw_own_roi_mean_rgb']=mean_tuple(pw,(0,0,g['w'],g['h']));
                    if prev_dx is not None and last['same_pixels_as_prev_dxgi'] is False:
                        # Diagnostic known blue-vs-yellow window phase only: not full-screen pixel identity or binding proof.
                        last['pw_matches_dxgi_same_colour_phase']=bool((own_region[0]-own_region[2]>15)==(pw[10:130,20:300].mean(axis=(0,1))[0]-pw[10:130,20:300].mean(axis=(0,1))[2]>15))
                if len(frames)<=3:Image.fromarray(np.array(pw,copy=True)).save(out/f'printwindow-frame-{j:02d}.png')
            prev_pw=pw.copy()
            # Two changes and later restoration, over few sample states. Pump native own widget after state change, no actions/input.
            if j==2:
                label.configure(text='Export saved. Invoice 2027.',bg='#79b4ff');root.configure(bg='#79b4ff');label_txt='Export saved. Invoice 2027.'
            if j==7:
                label.configure(text='Export saved. Invoice 2026.',bg='#f6df7a');root.configure(bg='#f6df7a');label_txt='Export saved. Invoice 2026.'
            if j in (2,7):
                for _ in range(4):root.update_idletasks();root.update();time.sleep(.02)
            time.sleep(.025)
        for row in frames:row['_pw_assigned']=None if row.get('_pw_assigned') is None else int(row['_pw_assigned']);
        # Actual flag semantics: force False contract without blocking queue and trace host frame counter during frozen own window.
        cached=[];ta=int(src.cam.latest_frame_ticks or 0);ti=[]
        for k in range(8):
            kt=time.perf_counter_ns();cf=src.grab(new_frame_only=False);km=(time.perf_counter_ns()-kt)/1e6
            if cf is not None:cached.append({'request_index':k,'ms':km,'identical_to_final_dx_frame':bool(np.array_equal(np.asarray(cf),frozen)),'host_frame_counter':int(src.cam.latest_frame_ticks or 0)});time.sleep(.025)
        tb=int(src.cam.latest_frame_ticks or 0)
        dat={'tool':'T629-own-Tk-DXGI-PrintWindow-paired','dxgi_available':True,'backend':'dxcam0.3.0 actual DXGIDuplicator with NumPy processor, public grab(new_frame_only=True/False) in bounded one-shot calls','process_id':os.getpid(),'geometry':g,'frames_observed':len(frames),'frames':frames,'unchanged_candidates':[x['frame'] for x in frames[1:] if x.get('same_pixels_as_prev_dxgi')],'changed_full_boxes':[x.get('changed_region_full') for x in frames],'printwindow_changed_boxes':[x.get('pw_region_abs') for x in frames],'pw_raw_shape':list(pw.shape),'frozen_cache_control':{'samples':cached,'start_host_counter':ta,'end_host_counter':tb,'end_counter_delta':tb-ta},'timings_ms':{'dx_grab':statistics.median(o['ms'] for o in log if o['phase']=='capture_dx'),'pw_grab_including_rgb':statistics.median(o['ms'] for o in log if o['phase']=='capture_pw'),'dx_diff':statistics.median(calls) if calls else None,'pw_diff':statistics.median(o['pw_diff_ms'] for o in frames if 'pw_diff_ms' in o),'dx_success_grab':statistics.median(q['capture_ms'] for q in frames) if frames else None},'recorded_operations':log,'notes':['Only the small own Tk rectangle is saved as PNG; full DXGI arrays stay in volatile RAM, no full-frame disk logs/telemetry. Native side positioning no Win32 click/typing to other windows.','Public poll missing a new frame is not GPU absence. Cache False may reproduce the last pixels while underlying host counter advances; pixel diff is criterion for visible delta, not host counter increment.','PrintWindow may differ from desktop due to Windows frame composition/occlusion, capture misses immediate repaint; matching independent motion or checksum requires true same-phase control.','Timing scope one-shot short test, not stable fps; pixel processing + Python allocations included, no hard promise for general runtime.']};plain=json.dumps(dat,ensure_ascii=False,indent=2)+'\n';(out/'paired-summary.json').write_text(plain,encoding='utf8');print(json.dumps({k:dat[k] for k in ('frames_observed','unchanged_candidates','changed_full_boxes','printwindow_changed_boxes','geometry','frozen_cache_control')},ensure_ascii=False)[:3800]);return 0
    except Exception as ex:
        (out/'measure-error.txt').write_text(traceback.format_exc()[-3000:],encoding='utf8');return 2
    finally:
        if root is not None:
            try:root.destroy()
            except Exception:pass
        try:src.close()
        except Exception:pass
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);o=ap.parse_args().output.resolve();o.mkdir(exist_ok=True);raise SystemExit(main(o))
