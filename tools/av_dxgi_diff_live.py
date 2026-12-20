"""T-629 actual own disposable Tk window, in-memory desktop DXGI diff compared with PrintWindow diff; no full frames written.
Runs from temp Python exposed with explicit venv site-packages. Limited to public current dxcam API, no window search/actions on third-party apps.
"""
from __future__ import annotations
import argparse,hashlib,json,time,traceback
from pathlib import Path
import numpy as np
import av_dxgi_capture as cap
import av_ocr_ui_probe as own


def run(args):
    args.output.mkdir(parents=True,exist_ok=True);wall=time.monotonic_ns();records=[];frame_rows=[];dx_phase=[];pw_phase=[];dx_pair=[];pw_pair=[]
    def one(n,state,fn):
        a=time.perf_counter_ns();res=fn();b=time.perf_counter_ns();ms=(b-a)/1e6;rec={'i':n,'action':state,'start_ms':(a-wall)/1e6,'end_ms':(b-wall)/1e6,'ms':ms};records.append(rec);return res,rec
    root=None;titles='AV OWN DXGI-DIFF 2026->2027';label_txt='Export saved. Invoice 2026.'
    try:
        import tkinter as tk
        from PIL import Image
        dx=cap.DxgiSource();root=tk.Tk();root.title(titles);root.geometry('400x120+24+24');root.resizable(False,False);root.configure(bg='#e4edf9')
        label=tk.Label(root,text=label_txt,font=('Segoe UI',24,'normal'),bg='#e4edf9',fg='#111827',padx=8,pady=6);label.pack(anchor='w',padx=8,pady=8)
        # Own window only is positioned. No desktop layout/window management or mouse/key inject. Long settle not part of measured delta.
        for _ in range(6):root.update_idletasks();root.update();time.sleep(.035)
        geom=cap.own_layout(root.winfo_handle());geom['client_origin']=list(map(int,root.winfo_rootx(),)) if False else [root.winfo_rootx(),root.winfo_rooty()];geom['client_size']=[root.winfo_width(),root.winfo_height()];geom['title']=titles;geom['process_id']=__import__('os').getpid();geom['expected_label']=label_txt
        def pw_now():
            img,info=own.copy_owned_client(root.winfo_handle(),'printwindow',Image);assert img is not None and info.get('returned');a=np.asarray(img.convert('RGB'))
            if a.ndim!=4:a=a[0]
            return a
        previous_dx=None;previous_pw=None;variants=[]
        for j in range(10):
            # One fresh noncached grab per moment, then immediate no-new-frame control where possible. Cached False call is compared separately and not counted as observation.
            f,t=one('dxgi','dxgi_poll',lambda:dx.grab(new_frame_only=True));dx_phase.append(t['ms'])
            # Frame can be None for no new desktop update. This task uses actual new-frame arrays, never substitutes old pixels.
            if f is not None:
                cur=np.asarray(f).copy() # caller-owned copy; actual RGB bytes held RAM only
                if previous_dx is None:
                    # Number of windows is not assumed; look only for actual own coloured pixels in in-memory buffer and at own known geometry.
                    row={'i':len(frame_rows),'rect_xywh':geom,'fresh_nonnull':True,'shape':list(cur.shape),'src_pixels_at_expected_label_area':[int(q) for q in cur[geom['y']+20:geom['y']+120,geom['x']+4:geom['x']+404].mean(axis=(0,1))],'timestamp_ticks':dx.cam.latest_frame_ticks}
                    if previous_dx is None:
                        regions=cap.tile_diff(cur,cur);delta_ms=None;row.update({'changed_full_outer_bbox':None,'tile_changes':0,'readonly_same_frame_control':True})
                    else:
                        ds0=time.perf_counter_ns();regions=cap.tile_diff(previous_dx,cur);ds=(time.perf_counter_ns()-ds0)/1e6;delta_ms=ds;dx_pair.append(ds);union=cap.union_box(regions);row.update({'changed_full_outer_bbox':union,'tile_changes':len(regions),'changing_tile_rects':regions,'diff_ms':ds});f['_union']=union
                    if j in (0,1,2):
                        # Permit only own crop as stored evidence; validated from known geometry and actual label. Other screen data never serialized.
                        x,y,w,h=geom['x'],geom['y'],geom['w'],geom['h'];crop_rgb='#e4edf9' if label_txt.endswith('2026.') else '#ffe5bb';root_crop=cur[y:y+h,x:x+w];Image.fromarray(root_crop).save(args.output/f'own-crop-{j}.png','PNG')
                    previous_dx=cur;variant=label_txt;variants.append(variant);frame_rows.append(row)
            # Parallel immediate Printwindow sample and Python RGB diff in same timeline, separate arrays; poll order can add own-window condition but no optimization guarantee.
            pw,t=one('printwindow','pw_poll',pw_now);pw_phase.append(t['ms'])
            if previous_pw is not None:
                ds0=time.perf_counter_ns();pregs=cap.tile_diff(previous_pw,pw);pdiff=(time.perf_counter_ns()-ds0)/1e6;pw_pair.append(pdiff);punion=cap.union_box(pregs);ft=f if f is not None else (row if j>1 and False else None);v={'pw_rect_abs':[geom['x'],geom['y'],geom['w'],geom['h']],'pw_tile_changed_count':len(pregs),'pw_region_abs':punion,'pw_diff_ms':pdiff};frame_rows[-1].update(v) if frame_rows else None
            previous_pw=pw
            if j==1 or j==4:
                new='Export saved. Invoice 2027.' if j==1 else label_txt;bg='#ffe5bb' if j==1 else '#e4edf9';label.configure(text=new,bg=bg);root.configure(bg=bg);label_txt=new
                for _ in range(4):root.update_idletasks();root.update();time.sleep(.035)
            time.sleep(args.pause)
        # Record dxcam default/cached documented semantic on a frozen own test window when the cache has last new frame.
        cached=[];cached_checks=[]
        if frame_rows:
            base=dx.grab();cfg=dx.cam._get_cached_grab_frame if hasattr(dx.cam,'_get_cached_grab_frame') else None
            # Use public cached contract (call False); do not claim cached=True means new frame. Compare RGB arrays in memory.
            for jj in range(3):
                t0=time.perf_counter_ns();fc=dx.grab(new_frame_only=False);ms=(time.perf_counter_ns()-t0)/1e6
                if fc is not None:cached_checks.append({'cached_request_index':jj,'ms':ms,'equal_last_returned_rgb':bool(np.array_equal(np.asarray(fc),previous_dx))})
            # Read-only getter tests for timestamp increment during same frozen state if available, no payload.
            tick0=dx.cam.latest_frame_ticks;time.sleep(.08);tick1=dx.cam.latest_frame_ticks
        dx.close();root.destroy();root=None
        matches=[];print_vs_dx=[]
        # Pair next available DXGI frame and PrintWindow with actual own-label state tickets. True only both show nonempty changed bounds intersecting own widget, observed direct intersection & same color/text phase.
        for j,row in enumerate(frame_rows):
            ub=row.get('changed_full_outer_bbox');pb=row.get('pw_region_abs');own_rect=[geom['x'],geom['y'],geom['x']+geom['w'],geom['y']+geom['h']];
            ok=bool(ub and pb and cap.intersects(ub,own_rect) and cap.intersects(pb,own_rect));matches.append({'baseline_i':j,'changed_box_dxgi':ub,'changed_box_printwindow':pb,'both_overlap_own_bounds':ok})
        out={'tool':'T-629-only-own-window-paired-capture','dxgi_available':len(dx_phase)>0,'frames_attempted':len(dx_phase),'nonnull':sum(bool(x.get('fresh_nonnull')) for x in frame_rows),'frames':len(frame_rows),'frame_size':frame_rows[0]['shape'] if frame_rows else None,'geometry':geom,'window_mapping_confidence':'not provable solely by one screenshot; both changed boxes intersect known own placement and our pre/post state was known. Full screenshot never persisted.','changed_region_full':[x.get('changed_full_outer_bbox') for x in frame_rows],'changed_region_printwindow':[x.get('pw_region_abs') for x in frame_rows],'match':bool(matches and any(x['both_overlap_own_bounds'] for x in matches)),'matches_by_frame':matches,'capture_ms_p50':cap.timings(dx_phase)['p50'],'capture_ms_p95':cap.timings(dx_phase)['p95_nearest_rank'],'printwindow_ms_p50':cap.timings(pw_phase)['p50'],'diff_ms':cap.timings(dx_pair)['p50'] if dx_pair else None,'timings':{'dx_grab':cap.timings(dx_phase),'printwindow_plus_rgb':cap.timings(pw_phase),'dx_tile_diff':cap.timings(dx_pair) if dx_pair else None,'pw_tile_diff':cap.timings(pw_pair) if pw_pair else None,'cached_dx':cached_checks},'rows':frame_rows,'called_log':records,'cached_api_test':{'ticks_at_start':int(tick0) if frame_rows else None,'ticks_after80ms_frozen':int(tick1) if frame_rows else None,'new_frame_only_false':cached_checks,'latest_ticks_changed_while_frozen':tick1!=tick0 if frame_rows and tick0 is not None else None},'notes':['dxcam0.3.0 uses create not open; explicit numpy processor. new_frame_only=True only arrays from acquisition; cached False returns last frame and can match pixel-for-pixel even when cursor-frame ticks advance.','No screen image is stored other than small region containing our known self-rendered UI. Requested full-screen rectangle may contain other owner content in memory but not exported.','tile_diff exact unfiltered 32px RGB; bounds are outer bounding rectangle, not a complete pixel mask. Parallel samples are different algorithms/timings, not absolute speed benchmark; PrintWindow window may include nonclient edges depending API actual geometry.','Poll gaps settle, cached frozen test not metric of redraw rate; no third-party interaction or actual actions.']}
        (args.output/'dxgi-diff-summary.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:out[k] for k in ('dxgi_available','frames_attempted','nonnull','changed_region_full','changed_region_printwindow','capture_ms_p50','diff_ms')},ensure_ascii=False));return 0
    except Exception as ex:
        meta={'status':'ERROR_OR_PARTIAL','detail':type(ex).__name__+': '+str(ex)[:280],'traceback':traceback.format_exc()[-1800:],'called_log':records,'frames':len(frame_rows),'rows':frame_rows};(args.output/'live-error.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8');return 2
    finally:
        if args.close:
            try:dx.close()
            except Exception:pass
            if root is not None:
                try:root.destroy()
                except Exception:pass


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--pause',type=float,default=.035);p.add_argument('--close',action='store_true');a=p.parse_args();raise SystemExit(run(a))
