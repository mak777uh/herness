"""T-629 actual pixel delta in full desktop RAM; own region crops evidence only. Uses temp dxcam0.3 only; no open alias exists."""
from __future__ import annotations
import argparse,json,time,sys,os,traceback
from pathlib import Path
import numpy as np
import av_dxgi_capture as cap
import av_ocr_ui_probe as own
import av_dxgi_diff_harness as dx_h


def stat(values,label):
    a=sorted(float(v) for v in values);return {'n':len(a),'p50_ms':a[(len(a)-1)//2],'min_ms':a[0] if a else None,'max_ms':a[-1] if a else None,'samples_ms':a}


def delta_report(rows,pw_first_frame_diff_count):
    # Report rectangle correspondence explicitly: an outer screen delta may include another app. Don't label partial agreement exact match.
    out=[]
    for x in rows:
        if x.get('dxgi_changed') is False:
            out.append({'frame':x['frame'],'pixel_delta_recorded':False,'reason':'same RGB as last fresh capture'})
            continue
        a=x.get('changed_full');b=x.get('printwindow_rect');d=x.get('own_delta_roi');geom=x.get('own_bounds')
        ints=cap.intersects(a,b) if isinstance(a,list) and isinstance(b,list) else False
        out.append({'frame':x['frame'],'changed_region_full':a,'changed_region_printwindow':b,'raw_changed_full_equals_printwindow':a==b if a is not None and b is not None else None,'both_overlap':ints,'dxgi_outer_intersect_own':cap.intersects(a,geom) if a else None,'pw_outer_intersect_own':cap.intersects(b,geom) if b else None,'own_roi_delta_observed_by_pixel_equality':d,'dxp':x.get('dxp')})
    return out


def main(output):
    import dxcam,inspect
    from PIL import Image
    import tkinter as tk
    out=Path(output);out.mkdir(parents=True,exist_ok=True);src=dx_h.TempDxcamSource();geom=None;rows=[];ops=[];wall=time.perf_counter_ns();root=None;previous=None;pwprior=None;tmp_frames=[];label_text='Export saved. Invoice 2026.';last_dx_ticks=None;dx_time=[];pw_time=[];diff_time=[];pwdiff_time=[];render_state=[];current_ticket=None
    def now():return (time.perf_counter_ns()-wall)/1e6
    try:
        root=tk.Tk();root.title('T629 own differential capture');root.geometry('650x150+24+24');root.resizable(False,False);root.configure(bg='#ffdf73')
        label=tk.Label(root,text=label_text,bg='#ffdf73',fg='#161c28',font=('Segoe UI',18),padx=8,pady=7);label.pack(anchor='w',padx=10,pady=8)
        root.update_idletasks();root.deiconify();root.lift();root.attributes('-topmost',True)
        # Only own window styled yellow, contrasting with light/dark backgrounds and untouched desktop. Window position/geometry from own source.
        for _ in range(5):root.update_idletasks();root.update();time.sleep(.03)
        geom=cap.own_layout(root.winfo_id());geom.update({'client_origin':[root.winfo_rootx(),root.winfo_rooty()],'client_size':[root.winfo_width(),root.winfo_height()],'own_bounds':[geom['x'],geom['y'],geom['x']+geom['w'],geom['y']+geom['h']],'pid':os.getpid(),'title':root.title(),'theme_colors':['yellow','blue'],'rendered_text':label_text})
        phase='yellow';phase_dir={}
        def pump():
            for _ in range(4):root.update_idletasks();root.update();time.sleep(.02)
        for i in range(18):
            t=time.perf_counter_ns()
            try:
                dx=src.grab(new_frame_only=True);dm=(time.perf_counter_ns()-t)/1e6;dx_time.append(dm)
            except Exception as ex:ops.append({'at_ms':now(),'what':'grab_error','detail':str(ex)[:170]});dm=None;dx=None
            stamp=now();ticks=int(src.cam.latest_frame_ticks or -1);tickset=[None,None,None,None];
            if dx is not None:
                tickset[0]=(last_dx_ticks is not None and ticks<0);tickset[1]=ticks<0;tickset[2]=(last_dx_ticks!=ticks);last_dx_ticks=ticks
            t=time.perf_counter_ns();pic,winfo=own.copy_owned_client(root.winfo_id(),'printwindow',Image);pm=(time.perf_counter_ns()-t)/1e6;pw_time.append(pm);pw=np.asarray(pic.convert('RGB'))
            if pw.ndim==4:pw=pw[0]
            ownbounds=geom['own_bounds'];x,y,xx,yy=ownbounds
            row={'frame':len(rows),'poll':i,'at_ms':stamp,'dxgi_new_frame_return_ms':dm,'printwindow_rgb_ms':pm,'dxgi_tick_available':tickset,'reported_phase':phase,'text_phase':label_text,'new_frame_return':dx is not None,'pw_shape':list(pw.shape),'pw_frame_has_expected_bounds':list(pw.shape)[:2]==[geom['h'],geom['w']]}
            if dx is not None:
                if dx.shape!=(1080,1920,3):raise ValueError('unexpected own-host primary pixel shape')
                # Acquire and preserve in-memory RGB array only; deliver restricted own window crop.
                row['dxgi_shape']=list(dx.shape);cropdx=dx[y:yy,x:xx].copy();row['own_pw_px_same']=bool(np.array_equal(cropdx,pw[:geom['h'],:geom['w']]));row['dxgi_own_roi_pure_yellow_or_blue']=bool(cropdx.shape[:2]==(geom['h'],geom['w']) and float(cropdx.mean())>80);row['own_roi_mean_rgb_dxgi']=[round(float(v),3) for v in cropdx.mean(axis=(0,1))];row['own_roi_mean_rgb_pw']=[round(float(v),3) for v in pw[:geom['h'],:geom['w']].mean(axis=(0,1))]
                row['same_full_dxgi_as_last_return']=None if previous is None else bool(np.array_equal(previous,dx));row['dxgi_changed']=None if previous is None else not row['same_full_dxgi_as_last_return']
                row['own_region_rgb_equal_previous_dxgi']=None if previous is None or 'prev_own_crop' not in row else bool(np.array_equal(cropdx,prev_crop))
                if previous is not None:
                    d=time.perf_counter_ns();tiles=cap.tile_diff(previous,dx);dt=(time.perf_counter_ns()-d)/1e6;diff_time.append(dt);outer=cap.union_box(tiles);row.update({'changed_full':outer,'tiles_count':len(tiles),'diff_ms':dt,'own_delta_roi':bool(np.any(cropdx!=prev_crop))});row['dxp']=dt
                else:row['changed_full']=None
                if len(tmp_frames)<3:Image.fromarray(cropdx).save(out/f'own-dxgi-crop-{i:02d}.png')
                if len(tmp_frames)<2:Image.fromarray(pw.copy()).save(out/f'own-pw-frame-{i:02d}.png')
                prev_crop=cropdx.copy();previous=dx.copy();tmp_frames.append(row['frame']);
            t=time.perf_counter_ns();pdm=(time.perf_counter_ns()-t)/1e6
            if pwprior is not None:
                a=time.perf_counter_ns();pix=cap.tile_diff(pwprior,pw);pt=(time.perf_counter_ns()-a)/1e6;pwdiff_time.append(pt);u=cap.union_box(pix);rect=None if u is None else [u[0]+geom['client_origin'][0],u[1]+geom['client_origin'][1],u[2]+geom['client_origin'][0],u[3]+geom['client_origin'][1]];row['printwindow_changed_rect_abs']=rect;row['printwindow_changed_rect_local']=u;row['printwindow_tiles_count']=len(pix);row['printwindow_diff_ms']=pt;row['pw_changed_own_color_region']=rect
            pwprior=pw.copy();rows.append(row);ops.append({'at_ms':now(),'frame':row['frame'],'poll_i':i,'dxgi_capture_ms':dm,'dxgi_diff_ms':row.get('diff_ms'),'pw_cap_ms':pm,'pw_diff_ms':row.get('printwindow_diff_ms'),'ticket_snapshot':current_ticket})
            # Observe our own text/colour change at fixed timepoints; repaint is not included as test time; no calls into other windows nor synthetic system input.
            if i==2:
                phase='blue';label_text='Export saved. Invoice 2027.';current_ticket={'kind':'paint_started','text':label_text,'phase':phase};label.configure(text=label_text,bg='#68b4ff');root.configure(bg='#68b4ff');phase_dir['blue']=len(rows);pump();current_ticket['mutation_finished_ms']=now()
            if i==3:
                # Known small delayed variation in SAME own window while frozen, for contrast with immediate frame3 capture. No caching state manually forced.
                phase='blue+variant';current_ticket={'kind':'own_variant_started','text':label_text,'phase':phase};label.configure(text='Export saved. Invoice 2027!',fg='#7b2200');pump();current_ticket['mutation_finished_ms']=now()
            if i==8:
                phase='yellow';label_text='Export saved. Invoice 2026.';current_ticket={'kind':'repaint_started','text':label_text,'phase':phase};label.configure(text=label_text,fg='#161c28',bg='#ffdf73');root.configure(bg='#ffdf73');phase_dir['yellow_return']=len(rows);pump();current_ticket['mutation_finished_ms']=now()
            time.sleep(.025)
        # Frozen gap: one-shot new_frame_only=False should only use already cached array if Acquire0 reports unavailable; confirm real measurements, no synthetic injection.
        cachechecks=[];counter_records=[];before_cache=previous.copy()
        for j in range(8):
            t=time.perf_counter_ns();resp=src.grab(new_frame_only=False);ms=(time.perf_counter_ns()-t)/1e6;counter_records.append({'i':j,'returned':resp is not None,'ms':ms,'tick_before':int(src.cam.latest_frame_ticks or -1)})
            if resp is not None:
                # Preserve numeric only and discard returned full desktop frame immediately. A pixel-identical response to frozen cache is cached candidate not uniquely proven fresh.
                cachechecks.append({'i':j,'ms':ms,'returned_same_as_final_saturated_desktop_pixels':bool(np.array_equal(resp,previous)),'different_from_final':not np.array_equal(resp,previous)})
            time.sleep(.032)
        result={'tool':'T629-managed-DXGI-paired-own-Tk','dxgi_available':True,'backend':{'name':'dxcam0.3.0','open_exists':hasattr(dxcam,'open'),'create_signature':str(inspect.signature(dxcam.create)),'created':'output_idx=0, backend=dxgi, processor_backend=numpy, output_color=RGB','duplicator':type(src.cam._duplicator).__module__+'.'+type(src.cam._duplicator).__name__},'geometry':geom,'geometry_changed_states':phase_dir,'frames_observed':len(rows),'rows':rows,'matches_own_roi':[x['frame'] for x in rows if x.get('own_delta_roi') is True],'full_boxes_intersect_own':[x['frame'] for x in rows if isinstance(x.get('changed_full'),list) and cap.intersects(x['changed_full'],geom['own_bounds'])],'full_delta_boxes_equal_pw_boxes':[x['frame'] for x in rows if isinstance(x.get('changed_full'),list) and x['changed_full']==x.get('printwindow_changed_rect_abs')],'speed':{'dxgi_grab_including_processing':stat(stat_values(dx_time)['samples_ms'] if False else dx_time,'g'),'printwindow_poll_including_rgb':stat(pw_time,'p'),'full_rgb_diff_and_bounding':stat(diff_time,'d'),'pw_rgb_diff_and_bounding':stat(pwdiff_time,'w')},'cache_test':{'target_pixel_equality':cachechecks,'timestamps':counter_records},'samples_operations':ops,'semantic_notes':['One-shot grab(new_frame_only=True) checks Acquire0; new_frame_only=False uses last cached array when no new available. Current dxcam wheel 0.3 uses create not requested open API, explicitly NumPy.','latest_frame_ticks may remain-1 for a real new-frame return, so ticks not UI repaint identity. Do not use tick delta for actual display updates.','Full changed bounding rectangle (outer) may include other unrelated moving apps; NOT the own-window tight box. Small own delta within ROI more useful but cannot attribute global motion/colour without tracked own bounds.','PrintWindow and DXGI are asynchronous desktop observations not synchronized in same acquisition event; PW colour can differ by minor rounding/mixed antialias. No hidden window manipulation.']}
        (out/'dxgi-diff-summary.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8');print(json.dumps({'frames':len(rows),'speed':result['speed'],'matches':result['matches_own_roi'],'full_intersects':result['full_boxes_intersect_own'],'equality_full_pw':result['full_delta_boxes_equal_pw_boxes'],'cache_n':len(cachechecks),'cache_equal_count':sum(q['returned_same_as_final_saturated_desktop_pixels'] for q in cachechecks)}));return 0
    except Exception as e:
        (out/'run-error.txt').write_text(traceback.format_exc()[-2400:],encoding='utf8');return 2
    finally:
        if root is not None:
            try:root.destroy()
            except Exception:pass
        try:src.close()
        except Exception:pass


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args();raise SystemExit(main(args.output))
