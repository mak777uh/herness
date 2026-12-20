"""T-614 own-window minimal change sensor via PrintWindow polling, NOT DXGI/WGC, no actions or foreign pixels.

Pure event/diff/coalescing functions are safe offline; live invocation needs explicit temp engine/Pillow/output and creates own Tk only.
Green capture diff ≠ semantic verification; even large OCR can be wrong and repeat failures. Measure existing execution honestly.
"""
from __future__ import annotations
import copy
import argparse,ctypes as cb
from ctypes import wintypes as w
import json,os,time,traceback
from pathlib import Path
import statistics,subprocess,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from av_ocr_ui_probe import copy_owned_client,sha
from av_ocr_metrics import observe
W,H=680,220


def tile_diff(previous,current,width,height,tile,coordinates=False):
    """Actual raw RGB bytes. Changed iff any pixel in tile differs; returns tile-aligned pixel rectangles (not tile indices)."""
    stride=width*3
    if width<=0 or height<=0 or tile<1 or len(previous)!=len(current) or len(current)!=height*stride:raise ValueError('invalid packed-RGB or tile size')
    found=[]
    for y in range(0,height,tile):
        for x in range(0,width,tile):
            ww=min(width-x,tile);hh=min(height-y,tile)
            if any(previous[(y+dy)*stride+x*3:(y+dy)*stride+(x+ww)*3]!=current[(y+dy)*stride+x*3:(y+dy)*stride+(x+ww)*3] for dy in range(hh)):found.append({'x':x,'y':y,'w':ww,'h':hh})
    return found if coordinates else [(x//tile,y//tile) for x,y in [(r['x'],r['y']) for r in found]]


def coalesce_tiles(changed,width,height,gap=0):
    """Join touching or Chebyshev-near coords; returns isolated conservative bboxes, no overlap. gap ≥0 coords."""
    if width<1 or height<1 or gap<0:raise ValueError('bad geometry/gap')
    rects=[]
    for r in changed:
        if isinstance(r,dict):x,y,w0,h0=r['x'],r['y'],r['w'],r['h']
        else:x,y=r[:2];w0,h0=None,None
        if not all(isinstance(v,int) and not isinstance(v,bool) for v in (x,y)) or x<0 or y<0 or x>=width or y>=height or (w0 is not None and (w0<1 or h0<1 or x+w0>width or y+h0>height)):raise ValueError('out of range rect/coord')
        rects.append({'x':x,'y':y,'w':w0 if w0 is not None else min(width-x,32),'h':h0 if h0 is not None else min(height-y,32)})
    # Ignore duplicate inputs through index-near graph; representative only.
    unique=[];seen=set()
    for r in rects:
        k=(r['x'],r['y'],r['w'],r['h'])
        if k not in seen:seen.add(k);unique.append(r)
    parent=list(range(len(unique)))
    def root(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    def near(a,b):return max(0,max(b['x']-a['x']-a['w'],a['x']-b['x']-b['w']))<=gap and max(0,max(b['y']-a['y']-a['h'],a['y']-b['y']-b['h']))<=gap
    for i,a in enumerate(unique):
        for j in range(i+1,len(unique)):
            if near(a,unique[j]):parent[root(j)]=root(i)
    buckets={}
    for i,r in enumerate(unique):buckets.setdefault(root(i),[]).append(r)
    merged=[]
    for g in buckets.values():
        x0=min(r['x'] for r in g);y0=min(r['y'] for r in g);x1=max(r['x']+r['w'] for r in g);y1=max(r['y']+r['h'] for r in g);merged.append({'x':x0,'y':y0,'w':x1-x0,'h':y1-y0})
    return sorted(merged,key=lambda r:(r['y'],r['x'],r['w'],r['h']))


def to_event(ts_ms,frame,events,capture_ms,ocr_ms,changed_tiles,total_ms):
    if frame<0 or not isinstance(changed_tiles,list) or not isinstance(events,list):raise ValueError('frame/events/regions schema')
    if not all(isinstance(n,(int,float)) and not isinstance(n,bool) and n>=0 for n in (ts_ms,capture_ms,ocr_ms,total_ms)):raise ValueError('negative timing')
    built=[]
    for x in events:
        if x.get('type') not in {'initial','changed','ocr_failed','capture_failed'}:raise ValueError('unknown event type')
        r=x.get('rect')
        if not (isinstance(r,list) and len(r)==4 and all(isinstance(v,int) and v>=0 for v in r) and r[2]>0 and r[3]>0):raise ValueError('invalid rect x y w h')
        built.append(copy.deepcopy(x))
    return json.dumps({'ts_ms':ts_ms,'frame':frame,'events':built,'capture_ms':capture_ms,'ocr_ms':ocr_ms,'changed_tiles':changed_tiles,'total_ms':total_ms},ensure_ascii=False,separators=(',',':'),allow_nan=False)


def crop_ocr_tiles(prev,current,width,height,tile,ocr_roi,use_full=False):
    """One frame diff → conservative clusters. Re-OCR only ROI; no OCR for prev==cur. Does not detect invisible/unchanged semantics."""
    flags=tile_diff(prev,current,width,height,tile,True) if prev is not None else []
    if prev is None:regions=[{'x':0,'y':0,'w':width,'h':height}] if use_full else []
    else:regions=coalesce_tiles(flags,width,height)
    events=[];total_roi=0.0;corr=[]
    for i,r in enumerate(regions):
        ocr_start=time.perf_counter_ns()
        try:
            res=ocr_roi(r,f'region-{i}');ms=res['ms'];total_roi+=ms;events.append({'type':'initial' if prev is None else 'changed','text':res['text'],'rect':[r['x'],r['y'],r['w'],r['h']],'roi_ms':ms})
        except Exception as exc:events.append({'type':'ocr_failed','text':None,'rect':[r['x'],r['y'],r['w'],r['h']],'roi_ms':round((time.perf_counter_ns()-ocr_start)/1e6,4),'error':type(exc).__name__+': '+str(exc)[:130]})
    return events,flags,total_roi


def run(args):
    if sys.platform!='win32':raise RuntimeError('live demo only Windows self-created Tk')
    global W,H
    sys.path.insert(0,str(args.include_temp));from PIL import Image
    import tkinter as t
    native=args.engine.resolve();td=native.parent/'tessdata'
    if not native.is_file() or not (td/'eng.traineddata').is_file():raise ValueError('temp native engine and eng needed')
    if args.frames<1 or not (0<=args.change_at+args.change_every<args.frames):raise ValueError('owned change schedule needs frames')
    args.output.mkdir(parents=True,exist_ok=True);logpath=args.output/'events.jsonl';logpath.write_text('',encoding='utf8');timings=[]
    r=t.Tk();r.window_identity=id(r);r_identity=id(r);r.withdraw();r.title('AV own-change capture');r.geometry(f'{W}x{H}+32+32');r.resizable(False,False);bg='#e8eff7';fg='#12243a';bimg='#ffffff';r.configure(bg=bg)
    label=t.Label(r,text='Export saved. Invoice 2026.',font=('Segoe UI',20,'bold'),fg=fg,bg=bg,padx=9,pady=8);label.pack(anchor='w',padx=20,pady=(4,4));button=t.Button(r,text='Saved',font=('Segoe UI',20,'bold'),fg=fg,bg=bimg,activebackground='#cbd9ea',activeforeground=fg,padx=8,pady=6,relief='solid',bd=1,highlightthickness=1,command=lambda:None);button.pack(anchor='w',padx=24,pady=(0,4))
    r.update_idletasks();r.deiconify();r.lift();r.update()
    for _ in range(8):r.update_idletasks();r.update();time.sleep(.025)
    prev=None;real_events=[];true_state_changes=[]
    try:
        # PrintWindow returns actual window pixels only. Resize initial row once before measurement so wide bold controls fit inside viewport.
        fx=button.winfo_rootx()-r.winfo_rootx()+button.winfo_width()+16;fy=button.winfo_rooty()-r.winfo_rooty()+button.winfo_height()+16
        if fx>W or fy>H:
            W=max(W,fx);H=max(H,fy);r.geometry(f'{W}x{H}+32+32')
            for _ in range(5):r.update_idletasks();r.update();time.sleep(.02)
        for f in range(args.frames):
            mutate=[];program=time.perf_counter_ns()
            if f==args.change_at:label.configure(text='Export saved. Invoice 2027.');mutate.append('label_2026_to_2027')
            if f==args.change_at+args.change_every:button.configure(text='Save');mutate.append('button_Saved_to_Save')
            if f==args.change_at+2*args.change_every:label.configure(text='Export saved. Invoice 2026.');button.configure(text='Saved');mutate.append('return_to_2026_Saved')
            if mutate:
                for _ in range(4):r.update_idletasks();r.update();time.sleep(.02)
                state={'label':str(label.cget('text')),'button':str(button.cget('text')),'ready_ts_ms':time.perf_counter_ns()/1e6};true_state_changes.append(state)
            t0=time.perf_counter_ns();im,cap=copy_owned_client(r.winfo_id(),'printwindow',Image);capture_ms=(time.perf_counter_ns()-t0)/1e6
            if im is None or not cap.get('returned') or cap.get('error'):raise RuntimeError('OWN_PRINTWINDOW_FAILED '+str(cap))
            rgb=im.convert('RGB');assert rgb.size==(W,H) and any(lo!=hi for lo,hi in rgb.getextrema());cur=rgb.tobytes();rgb.save(args.output/f'frame-{f:02d}.png','PNG') # own actual frame only
            rois=[];region_files=[];capture_finished_ms=time.perf_counter_ns()/1e6
            def process(rect,tag):
                x,y,ww,hh=rect['x'],rect['y'],rect['w'],rect['h'];p=args.output/f'frame-{f:02d}-{tag}.png';rgb.crop((x,y,x+ww,y+hh)).save(p,'PNG');a=time.perf_counter_ns()
                # OCR is the sole native invocation; no OCR of text fields expected; raw text not used to retry or generate actions.
                with subprocess.Popen([str(native),str(p),'stdout','-l','eng','--oem','1','--psm','7'],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc:out,err=proc.communicate(timeout=35)
                ms=(time.perf_counter_ns()-a)/1e6
                if proc.returncode:raise RuntimeError('OCR exit '+str(proc.returncode)+' '+err.decode('utf8','replace')[:160])
                region_files.append(p.name)
                return {'ms':ms,'text':out.decode('utf8','replace'),'png':p.name}
            events,flags,ocrms=crop_ocr_tiles(prev,cur,W,H,args.tile,process,use_full=True)
            line_region_files=list(region_files)
            # Build times explicitly around capture + tiling + ALL OCR + own state writes. total excludes post-write JSON or PNG encoding.
            if prev is not None and mutate:
                # Changing case Saved→Save can visibly change only one bitmap glyph; flag against both known true transitions.
                transition='label_2026_to_2027' if 'label_2026_to_2027' in mutate else 'button_Saved_to_Save' if 'button_Saved_to_Save' in mutate else 'return_to_2026_Saved'; latency=(time.perf_counter_ns()/1e6)-true_state_changes[-1]['ready_ts_ms'];rois.append({'transition':transition,'state_ready_to_frame_latency_ms':latency,'state_ready_to_capture_end_ms':capture_finished_ms-true_state_changes[-1]['ready_ts_ms'],'true_widget_state':true_state_changes[-1],'tile_change_match':bool(flags)})
            # No second OCR invocation: region metric is the actual measured ocrms above.
            line=json.loads(to_event(time.perf_counter_ns()/1e6,f,events,capture_ms,ocrms,flags,0.0))
            # Use wall completion minus start includes all capture + difference + OCR + own file saves of frames; excludes final JSON mutation.
            line['total_ms']=(time.perf_counter_ns()-t0)/1e6
            line['mutation_schedule']=mutate;line['complete']=False;line['packed_rgb_sha256']=__import__('hashlib').sha256(cur).hexdigest()
            # The extra above is recorded by actual observed text below, not inferred OCR.
            line['actual_generated_label']=str(label.cget('text'));line['actual_generated_button']=str(button.cget('text'));line['changed_tiles']=flags;line['frame_png_sha256']=sha(args.output/f'frame-{f:02d}.png')
            line['region_png_files']=line_region_files
            if rois:line['first_change_observations']=rois
            with logpath.open('a',encoding='utf8',newline='\n') as a:a.write(json.dumps(line,ensure_ascii=False,separators=(',',':'))+'\n')
            timings.append(line);prev=cur
            time.sleep(args.pause)
    except Exception as exc:
        (args.output/'error.txt').write_text(type(exc).__name__+': '+str(exc)+'\n'+traceback.format_exc(),encoding='utf8');return 2
    finally:
        try:r.destroy()
        except t.TclError:pass
    done={'frame_owner_window_identity':r_identity,'event_file_sha256':sha(logpath),'native_pixels_definition':'packed RGB bytes from own PrintWindow capture; PNGs saved for audit only. Same generic diff/OCR path can consume WinForms client frame from sibling helper (separate evidence, no per-app logic).','schema':'agentview.shell.capture.r0','status':'MEASURED_OWN_TK_POLL_CAPTURE','scope':'Own disposable Tk client/window pixels via PrintWindow only; no DXGI, global capture, input or real file actions. OCR is raw evidence, no semantics mapping.','tile':args.tile,'frames':len(timings),'first_change_latency_definition':'True state applied+painted → first capture ROI response completion excluding JSON append; includes capture/polling pause/OCR for mutation frame, may see state change already happened. Total includes PNG save/IO & tiling; median and max help honest latency.','total_definition':'wall from frame_start to frame completion before JSON append. Includes capture, pixel diff, OCR calls and saving frame/ROI PNGs. Does NOT include external agent time, wakeup, or actual OS action latency.','latency_ms':[t['total_ms'] for t in timings],'median_total_ms':statistics.median(t['total_ms'] for t in timings),'max_total_ms':max(t['total_ms'] for t in timings),'capture_ms':[t['capture_ms'] for t in timings],'ocr_ms':[t['ocr_ms'] for t in timings],'changed_frame_indices':[t['frame'] for t in timings if t['changed_tiles']],'first_change_ms':[x['state_ready_to_frame_latency_ms'] for t in timings for x in t.get('first_change_observations',[])],'event_file':'events.jsonl','native_sha256':sha(native),'eng_sha256':sha(td/'eng.traineddata'),'true_widget_state_changes':true_state_changes}
    (args.output/'summary.json').write_text(json.dumps(done,ensure_ascii=False,indent=2)+'\n',encoding='utf8');return 0


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--engine',type=Path);p.add_argument('--include-temp',type=Path);p.add_argument('--output',type=Path);p.add_argument('--frames',type=int,default=10);p.add_argument('--tile',type=int,default=32);p.add_argument('--pause',type=float,default=.02);p.add_argument('--script-changes',action='store_true');p.add_argument('--change-at',type=int,default=2);p.add_argument('--change-every',type=int,default=3);a=p.parse_args(argv)
    if not all([a.engine,a.include_temp,a.output]):p.error('explicit --engine --include-temp --output needed for live own-window demo')
    return run(a)
if __name__=='__main__':raise SystemExit(main())
