"""T-614 shared pixel-only minidiff/OCR demo over captured own Tk and own WinForms RGB PNG files. No toolkit-specific diff/OCR branches."""
from __future__ import annotations
import argparse,json,subprocess,time,sys,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from av_shell_capture import tile_diff,coalesce_tiles,to_event
from av_ocr_ui_probe import sha

TAGS={'own-Tk':'own-Tk','own-WinForms':'own-WinForms'}


def process_provider(kit,args,engine,pil):
    src=args.output/kit;bindings=json.loads((src/'bindings.json').read_text(encoding='utf-8-sig'));listings=[x for x in bindings if x.get('kind','').endswith('_CAPTURE')];w,h=listings[0]['width'],listings[0]['height'];events={x['to_frame']:x for x in bindings if x.get('kind','').endswith('_PIXEL_CHANGE')};previous=None;log=[];stats=[]
    for frame in listings:
        i=frame['frame'];p0=src/frame['rgb_path'];rgb=pil.open(p0).convert('RGB');assert rgb.size==(w,h);copy=args.output/f'{kit}-frame-{i:02d}.png';rgb.save(copy,'PNG');raw_hash=sha(copy);start=time.perf_counter_ns();cur=rgb.tobytes()
        if previous is None:tiles=[];regions=[{'x':0,'y':0,'w':w,'h':h}]
        else:
            tiles=tile_diff(previous,cur,w,h,32,True);regions=coalesce_tiles(tiles,w,h)
        responses=[]
        for n,rect in enumerate(regions):
            x,y,ww,hh=rect['x'],rect['y'],rect['w'],rect['h'];p=args.output/f'{kit}-frame-{i:02d}-roi-{n}.png';rgb.crop((x,y,x+ww,y+hh)).save(p,'PNG');a=time.perf_counter_ns()
            with subprocess.Popen([str(engine),str(p),'stdout','-l','eng','--oem','1','--psm','7'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,stdin=subprocess.DEVNULL) as proc:out,err=proc.communicate(timeout=40)
            ms=(time.perf_counter_ns()-a)/1e6
            if proc.returncode: responses.append({'type':'ocr_failed','text':None,'rect':[x,y,ww,hh],'roi_ms':round(ms,4),'stderr':err.decode('utf8','replace')[:120]})
            else:responses.append({'type':'initial' if previous is None else 'changed','text':out.decode('utf8','replace'),'rect':[x,y,ww,hh],'roi_ms':round(ms,4)})
        ms=(time.perf_counter_ns()-start)/1e6;line=json.loads(to_event(time.monotonic_ns()/1e6,i,responses,0.0,sum(e['roi_ms'] for e in responses),tiles,0.0));line.update({'toolkit':kit,'full_window_ocr':previous is None,'frame_size':[w,h],'changed_pixel_rects':tiles,'roi_request_count':len(regions),'total_ms_measured_image_diff_and_OCR':ms,'toolkit_ui_mutation_ticket':frame['mutation'],'actual_generated_label':frame['observed_caption'],'actual_generated_button':frame['observed_button'],'source_sha256':raw_hash,'source_capture_field_note':'WinForms original renderer labels its field sha256 as digest of raw RGBA bytes not PNG file; cross-toolkit frames converted and canonical PNG-file hash recorded in source_sha256. Tk PNG raw captured decoded to same RGB.','render_world_ready_to_report_ms':time.time()*1000-events[i]['available_ms'] if i in events else None});log.append(line);stats.append({'frame':i,'total_ms':ms,'changed_pixels_tiles':len(tiles),'responses':len(regions),'ocr_ms':line['ocr_ms']});previous=cur
    return {'provider':kit,'measured_frames':len(log),'full_window_OCR_frames':sum(q['full_window_ocr'] for q in log),'candidate_event_count':sum(len(q['events']) for q in log),'ocr_failures':sum(e['type']=='ocr_failed' for q in log for e in q['events']),'delta_frames':[q['frame'] for q in log if q['changed_tiles']],'frame_timings':stats,'log':log}


def run(args):
    sys.path.insert(0,str(args.include_temp));from PIL import Image
    engine=args.engine.resolve();td=engine.parent/'tessdata';assert engine.is_file() and (td/'eng.traineddata').is_file();args.output.mkdir(parents=True,exist_ok=True);complete=[]
    for kit in TAGS:complete.append(process_provider(kit,args,engine,Image))
    sh=sha(engine);doc={'schema':'agentview.shell.shared-pixel.r0','status':'MEASURED_SHARED_PIXEL_PIPELINE_FOR_OWN_TEST_WINDOWS','scope':'Own provided Tk Paint/PrintWindow window and own native WinForms client screenshots. Same pixel diff/coalescing into actual OCR responses; no actions/semantics. Native toolkit specific render differs. PNG writes and fixed pauses inflate timing, separate world clocks not compared.','engine_sha256':sh,'same_core_for_both_toolkits':sha(Path(__file__).with_name('av_shell_capture.py')),'results':complete};(args.output/'shared-pixel-summary.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf8');return 0


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--engine',type=Path,required=True);p.add_argument('--include-temp',type=Path,required=True);p.add_argument('--output',type=Path,required=True);return run(p.parse_args(argv))
if __name__=='__main__':raise SystemExit(main())
