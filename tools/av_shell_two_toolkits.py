"""T-614 bounded app-agnostic probe: same PNG/raw RGB → 32px diff → coalesced ROI → real OCR for own Tk/WinForms. No toolkit branches in diff/OCR, no input/actions."""
import argparse,json,time,sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from av_shell_capture import tile_diff,coalesce_tiles,to_event
from av_ocr_metrics import observe
from av_ocr_ui_probe import sha

ROOT=Path(__file__).resolve().parents[1]


def run(args):
    sys.path.insert(0,str(args.include_temp));from PIL import Image
    engine=args.engine.resolve();assert engine.is_file() and (engine.parent/'tessdata'/'eng.traineddata').is_file()
    args.output.mkdir(parents=True,exist_ok=True);done={'schema':'agentview.shell.two-toolkits.r0','status':'MEASURING','scope':'Own disposable Tk and own native WinForms capture frames only; fixed same raw RGB diff/coalesce/OCR runtime code. No automation, user desktop, pixel semantics guarantee or proprietary app tests.','engine_sha256':sha(engine),'families':[]}
    for toolkit in ['own-Tk','own-WinForms']:
        src=args.output/toolkit;bindings=json.loads((src/'bindings.json').read_text(encoding='utf-8-sig'));first=next(x for x in bindings if x.get('kind','').endswith('CAPTURE'));w,h=first['width'],first['height'];frames={x['frame']:x for x in bindings if x.get('kind','').endswith('CAPTURE')};events={x['to_frame']:x for x in bindings if x.get('kind','').endswith('PIXEL_CHANGE')};prior=None;log=[];rows=[];real_ocr_tool=Tk=('own-Tk'==toolkit)
        for i in range(len(frames)):
            frame=frames[i];imgpath=src/frame['rgb_path'];assert sha(imgpath)==frame['sha256'];(args.output/f'{toolkit}-frame-{i:02d}.png').write_bytes(imgpath.read_bytes());pic=Image.open(imgpath);pic.load();assert pic.size==(w,h);rgb=pic.convert('RGB');cur=rgb.tobytes()
            if prior is None:regions=[{'x':0,'y':0,'w':w,'h':h}];pix=[]
            else:pix=tile_diff(prior,cur,w,h,32,True);regions=coalesce_tiles(pix,w,h,0)
            calls=[];ocr_start=time.perf_counter_ns()
            for n,rect in enumerate(regions):
                x,y,ww,hh=rect['x'],rect['y'],rect['w'],rect['h'];p=args.output/f'{toolkit}-frame-{i:02d}-roi-{n}.png';rgb.crop((x,y,x+ww,y+hh)).save(p,'PNG');start=time.perf_counter_ns()
                cmds=[str(engine),str(p),'stdout','-l','eng','--oem','1','--psm','7'];proc=subprocess.run(cmds,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=35);ms=(time.perf_counter_ns()-start)/1e6
                if proc.returncode:calls.append({'type':'ocr_failed','text':None,'rect':[x,y,ww,hh],'roi_ms':round(ms,4),'error':'exit '+str(proc.returncode)})
                else:
                    text=proc.stdout.decode('utf8','replace');calls.append({'type':'initial' if prior is None else 'changed','text':text,'rect':[x,y,ww,hh],'roi_ms':round(ms,4)})
            elapsed=(time.perf_counter_ns()-ocr_start)/1e6;trans=events.get(i);lat=(time.perf_counter_ns()/1e6-trans['available_ms']) if trans else None;line=json.loads(to_event(time.monotonic_ns()/1e6,i,calls,0.0,elapsed,pix,(time.perf_counter_ns()-ocr_start)/1e6));line['kind']='pixel_delta_measurement';line['toolkit']=toolkit;line['actual_state']={'label':frame['observed_caption'],'button':frame['observed_button']};line['source_sha256']=frame['sha256'];line['roi_ocr_only_ms']=elapsed;line['full_resync_ocr']=prior is None;line['render_world_timestamp_readout_to_roi_done_ms']=lat;line['changed_pixel_rects']=pix;line['roi_requests']=len(regions)
            # Complete run with wall time from known wall-clock ready timestamp through ROI output (not comparable to steady perf_counter loop time windows).
            log.append(line);rows.append(line);(args.output/'events.jsonl').write_text(''.join(json.dumps(q,ensure_ascii=False,separators=(',',':'))+'\n' for q in log),encoding='utf8');prior=cur
        done['families'].append({'toolkit':toolkit,'frame_count':len(frames),'N_full_frame_OCR':sum(x['full_resync_ocr'] for x in log),'N_roi_OCR':sum(x['roi_requests'] for x in log),'frames_with_changed_pixels':sum(bool(x['changed_tiles']) for x in log),'OCR_failures':sum(e['type']=='ocr_failed' for x in log for e in x['events']),'logs':log});(args.output/'two-toolkits-summary.json').write_text(json.dumps(done,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    done['status']='MEASURED_SAME_PIXEL_PIPELINE_BOTH_OWN_WINDOWS';(args.output/'two-toolkits-summary.json').write_text(json.dumps(done,ensure_ascii=False,indent=2)+'\n',encoding='utf8');return 0


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--engine',type=Path,required=True);p.add_argument('--include-temp',type=Path,required=True);p.add_argument('--output',type=Path,required=True);return run(p.parse_args(argv))
if __name__=='__main__':raise SystemExit(main())
