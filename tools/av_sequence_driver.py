"""T-648 fresh deterministic controlled sequence. One own Tk, large status OCR, click handlers target own buttons only.
Deliberate busy blocks on first click of Step1 and first Finish for distinct failure-injection runs before step-aware recovery. No blind retries.
"""
from __future__ import annotations
import sys,os,json,time,traceback,hashlib,subprocess,argparse
from pathlib import Path
import numpy as np
from PIL import Image
import tkinter as tk
import av_dxgi_diff_harness as capture
import av_attention_live as native
import av_shell_sequence as pol


def ocr_native(rgb,png,psm='6'):
    Image.fromarray(rgb).save(png);st=time.perf_counter_ns()
    try:
        p=subprocess.run([str(native.TESS),str(png),'stdout','--psm',psm,'--dpi','96','-l','eng'],capture_output=True,encoding='utf8',errors='replace',timeout=6);return {'text':p.stdout.strip(),'rc':p.returncode,'ms':(time.perf_counter_ns()-st)/1e6}
    except Exception as e:return {'text':'','rc':None,'ms':(time.perf_counter_ns()-st)/1e6,'err':type(e).__name__}


def run(E):
    C=E/'own-sequence';C.mkdir(parents=True,exist_ok=True);src=capture.TempDxcamSource();root=None;events=[];shots=[];err=[];guard=pol.Guard();mono=time.monotonic_ns();stage={'value':0,'clicks':[],'ignore_next':[False,False],'ignore_finish':False,'wrong_click':[]};timeline=[]
    try:
        root=tk.Tk();root.withdraw();root.title('T648 Sequential own guarded task');root.geometry('650x150+24+24');root.resizable(False,False);root.configure(bg='#edf2f7');status=tk.Label(root,text='Idle',font=('Segoe UI',20),bg='#edf2f7',fg='#142030',padx=10,pady=6);status.place(x=24,y=20,width=500,height=86);nb=tk.Button(root,text='Next',font=('Segoe UI',22,'bold'),bg='#c9e6fa',fg='#15202d',relief='raised',bd=3);nb.place(x=30,y=122,width=190,height=58);fb=tk.Button(root,text='Finish',font=('Segoe UI',22,'bold'),bg='#c9efd3',fg='#15202d',relief='raised',bd=3);fb.place(x=250,y=122,width=190,height=58);states=['Idle','Step 1','Step 2','Step 3','Done'];buttons={'Next':nb,'Finish':fb};root.attributes('-topmost',True)
        def set_model(k):
            stage['value']=k;status.configure(text=states[k],bg='#f8df8d' if k<4 else '#c6e6ca')
        def bad_click(action,seq):
            if action=='Finish' and stage['value']!=3:stage['wrong_click'].append({'which':action,'stage':stage['value'],'seq':seq,'prevented_because_wrong_precondition':True});return
            if stage['value']==4:stage['wrong_click'].append({'which':action,'stage':stage['value'],'seq':seq,'prevented_after_done':True});return
            stage['clicks'].append({'which':action,'ordinal':seq,'at_monotonic_ns':time.monotonic_ns(),'stage_at_click':stage['value'],'effect':'delivered_no_state_change_busy' if ((action=='Next' and stage['value'] in (0,1)) or(action=='Finish' and stage['value']==3)) else 'accepted'});return
        def on_next():bad_click('Next',len(stage['clicks'])+1+(0 if not stage['wrong_click'] else len(stage['wrong_click'])));return
        nextbtn=nb
        def respond_next():
            # Busy guard injects no visible progress for first Next when Idle (simulates unresponsive control), then later normal progress step1->step2. If Finish clicked while busy? not our plan.
            stage['clicks'][-1]['terminal_action']='Next';
            if len([x for x in stage['clicks'] if x.get('terminal_action')=='Next'])==1 and stage['value']==0:
                stage['clicks'][-1]['effect']='ignored_busy_no_change';return
            if stage['value']<3:set_model(stage['value']+1);stage['clicks'][-1]['effect']='verified_model_incremented'
            elif stage['value']>=3:stage['clicks'][-1]['effect']='NextNotValidAfterStep3_prevented';stage['clicks'][-1]['terminal_action']='NextInvalidGuard'
        def respond_finish():
            stage['clicks'][-1]['terminal_action']='Finish';
            if stage['value']!=3:stage['clicks'][-1]['effect']='not_at_precondition';return
            if not stage.get('finish_fault_injected'):
                stage['finish_fault_injected']=True;stage['clicks'][-1]['effect']='ignored_busy_no_change';return
            set_model(4);stage['clicks'][-1]['effect']='Done_real_handler'
        def on_next():
            bad_click('Next',len(stage['clicks'])+1);respond_next()
        def on_finish():
            bad_click('Finish',len(stage['clicks'])+1);respond_finish()
        nb.configure(command=on_next);fb.configure(command=on_finish);root.deiconify();root.lift();root.update_idletasks();root.update();x,y,w,h=root.winfo_rootx(),root.winfo_rooty(),root.winfo_width(),root.winfo_height();assert(x,y,w,h)==(33,62,650,150),(x,y,w,h)
        def settle(ms):
            end=time.perf_counter_ns()+int(ms*1e6)
            while time.perf_counter_ns()<end:root.update_idletasks();root.update();time.sleep(.009)
        def observe(tag):
            a=time.perf_counter_ns();f=src.grab(new_frame_only=True);t=time.perf_counter_ns()
            if f is None:return None,t-a
            crop=f[y:y+h,x:x+w].copy();st=pol.STATUS_REL;box=(st['x'],st['y'],st['x']+st['w'],st['y']+st['h']);sub=crop[box[1]:box[3],box[0]:box[2]];Image.fromarray(sub).save(C/f'{tag}-status.png');o=ocr_native(sub,C/f'{tag}-status-ocr.png');ss=pol.decode_status_from_digest_and_error(o['rc']==0,o['text']);token=len(shots)+1;obs=pol.Observation(token,hashlib.sha256(crop.tobytes()).hexdigest(),ss['state']);row={'token':token,'tag':tag,'capture_ms':(t-a)/1e6,'ocr_ms':o['ms'],'ocr_text':o['text'],'ocr_rc':o['rc'],'state':ss,'actual_model_stage':stage['value'],'total_observe_end_ms':(time.perf_counter_ns()-t)/1e6+((t-a)/1e6),'image_sha256':obs.frame_digest,'own_client_rect':[x,y,x+w,y+h],'mode':'DXGI primary RGB in RAM + native large own label OCR'};shots.append(row);return obs,(time.perf_counter_ns()-a)/1e6
        def action_send(act):
            before=time.monotonic_ns();a=time.perf_counter_ns();buttons[act].invoke();b=time.perf_counter_ns();return {'action':act,'ms':(b-a)/1e6,'invoked_at_ns':a,'own_invoke_complete_ns':b,'native_handle':buttons[act].winfo_id()}

        def receipt(tag,obs,dec,seconds=None):
            events.append({'tag':tag,'observation_token':obs.token if obs else None,'state':obs.state if obs else None,'decision':dec})
        # Recorded time budget: wait for own widget settle + readback before action. No blind repeat permitted on settled unexpected state.
        try:
            settle(250);initial,cap=observe('0-initial');d=guard.decide(initial);act=guard.authorize(initial);receipt('boot',initial,d)
            events[-1]['action']=act;events[-1]['observe_ms']=cap
            # actual explicit decision via guard API only once per obs; observe-tag below
            # initial was already seen; send its authorized click directly only once and record it separately.
            events[0]['action']=act
            if act is None:raise RuntimeError('boot no authorized route state '+initial.state)
            a=action_send(act);a['observation_token']=initial.token;events[0]['click_receipt']=a;events[0]['elapsed_ms']=(time.perf_counter_ns()-mono)/1e6
            # Deliberately no same-click retry; only new observation after waiting.
            obs=None
            for idx,(label,fault_state) in enumerate([('1-busy-agent',True),('2-reobserve-step1',False),('3-step2-route',False),('4-busy-finish',True),('5-reobserve-finish',False),('6-done-verify',False)]):
                tag='%d'%(idx+1);start=time.perf_counter_ns();settle(210);ob,c_ms=observe(tag)
                if ob is None:
                    guard.note_verdict('UNKNOWN','no_frame');raise RuntimeError('no frame '+tag)
                d=guard.decide(ob);a=guard.authorize(ob) if d['verdict']=='ACT' else None;e={'tag':label,'observation_token':ob.token,'state':ob.state,'decision':d,'action':a,'observe_ms':c_ms,'settle_plus_observe_ms':(time.perf_counter_ns()-start)/1e6};
                if a:
                    ar=action_send(a);e['click_receipt']=ar;e['action_elapsed_total_ms']=(time.perf_counter_ns()-start)/1e6
                else:e['phase_total_ms']=(time.perf_counter_ns()-start)/1e6
                events.append(e);settle(210)
            # Final fresh-only postcondition after last click and idle. No further click if already DONE.
            fob,c_ms=observe('7-independent-postverify');fd=guard.decide(fob);after=guard.authorize(fob);events.append({'tag':'final-independent-postcheck','observation_token':fob.token,'state':fob.state,'decision':fd,'action':after,'observe_ms':c_ms,'phase_total_ms':(time.perf_counter_ns()-mono)/1e6});assert after is None
            for k in (c for c in stage['wrong_click']):k['prevented']=True
            result={'schema':'herness.shell_sequence.r0','task':pol.contract_goal(),'scope':'Bounded self-owned Windows Tk task; one large status label OCR, button names supplied by static own fixture geometry not tiny-font OCR; deterministic policy readback, real own guarded clicks via Tk commands; first Next at Idle and first Finish at Step3 intentionally ignored to provoke unknowns. No external pointer/window, no user input or arbitrary application tested.','geometry':{'client_rect_abs':[x,y,x+w,y+h],'status_rel':pol.STATUS_REL,'buttons':pol.GEOMETRY},'observations':shots,'events':events,'guard_clicks':guard.clicks,'click_state_log':stage['clicks'],'blocked_wrong_clicks':stage['wrong_click'],'final_state':shots[-1]['state']['state'],'actual_final_stage':stage['value'],'success':pol.goal_complete(shots[-1]['state']['state']) and stage['value']==4,'errors':err,'verdict_history':guard.verdicts,'limitations':['Synthetic delay only via deterministic handlers ignoring first click. Callback delay below mouse polling interval; do not call this independent sub-millisecond performance benchmark.','OCR psm6 tuned solely to clean large status; unknown when empty/unrecognized, no blind retry.','Settle and OCR actual times reported; stable sequence only one run for timings.'],'timing_schema':'per-step observe actual; completion previous click through fresh verify includes controlled busy delay and OCR, not continuous production latency.'};(E/'sequence-live.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('result',[(q['tag'],q.get('state'),q.get('decision',{}).get('verdict'),q.get('action'),q.get('decision',{}).get('reason')) for q in events],'stages',stage['value'],'clicks',len(stage['clicks']),flush=True);return 0 if result['success'] else 2
        except Exception as ex:err.append(traceback.format_exc()[-2100:]);print(ex,flush=True);return 3
    except Exception as ex:err.append(traceback.format_exc()[-1800:]);return 3
    finally:
        try:src.close()
        except Exception:pass
        if root is not None:
            try:root.destroy()
            except Exception:pass
        (E/'sequence-error.json').write_text(json.dumps({'errors':err,'ticks':stage,'events':events,'observations':shots},ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);a=ap.parse_args();Path(a.output).mkdir(parents=True,exist_ok=True);raise SystemExit(run(Path(a.output)))
