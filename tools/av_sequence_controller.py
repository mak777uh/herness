"""T-648 deterministic self-own guarded sequence. Readable big status OCR, private test-only handlers and explicit busy guard.
Click command interface allows the controller to send a guard click on an unavailable-now own widget; no user state or other app targeted.
"""
from __future__ import annotations
import time,json,traceback,hashlib,subprocess,argparse
from pathlib import Path
from PIL import Image
import tkinter as tk
import av_dxgi_diff_harness as capture
import av_attention_live as native
import av_shell_sequence as P


def run(E):
    C=E/'own-shell';C.mkdir(parents=True,exist_ok=True);src=capture.TempDxcamSource();root=None;shots=[];events=[];err=[];guard=P.Guard();ctl={'stage':0,'clicks':[],'busy_remains':0,'wrong':[]};mono=time.monotonic_ns()
    try:
        root=tk.Tk();root.withdraw();root.title('T648 Shell sequence controlled own test');root.resizable(False,False);root.geometry('650x150+24+24');canvas=tk.Frame(root,bg='#eaf1f7');canvas.place(x=0,y=0,width=650,height=150);status=tk.Label(canvas,text='Idle',bg='#eaf1f7',fg='#142030',font=('Segoe UI',20),padx=10,pady=7);status.place(x=24,y=20,width=500,height=86);nb=tk.Label(canvas,text='Next',font=('Segoe UI',22,'bold'),bg='#bfddf5',fg='#15202d',bd=2,highlightthickness=2,relief='raised');nb.place(x=30,y=122,width=190,height=58);fb=tk.Label(canvas,text='Finish',font=('Segoe UI',22,'bold'),bg='#c8ead0',fg='#15202d',bd=2,highlightthickness=2,relief='raised');fb.place(x=250,y=122,width=190,height=58);buttons={'Next':nb,'Finish':fb};states=['Idle','Step 1','Step 2','Step 3','Done'];root.attributes('-topmost',True)
        def paint(k,disabled=False):
            color='#a5adb7' if disabled else '#eaf1f7';status.configure(text=states[k],bg=color);nb.configure(bg='#969da8' if disabled else '#bfddf5');fb.configure(bg='#969da8' if disabled else '#c8ead0')
        def send(action,why='own gesture'):
            b=buttons[action];k=ctl['stage'];ord_=len(ctl['clicks'])+1;record={'ordinal':ord_,'button':action,'at_ns':time.monotonic_ns(),'state_stage_before':k,'busy_attempt':why!='later-normal'};ctl['clicks'].append(record)
            if k==4:ctl['wrong'].append(ord_);record['effect']='prevented_done_no_state_change';return
            if action=='Finish' and k!=3:ctl['wrong'].append(ord_);record['effect']='prevented_precondition_no_state_change';return
            if (action=='Next' and k in (0,1)) or(action=='Finish' and k==3):
                # Each busy return to same state needs a fresh observation. A second command after re-observe is accepted; the UI first shows disabled colour for that return.
                ctl['busy_remains']+=1;b.configure(bg='#8e96a2');paint(k,True);record['effect']='busy_no_state_change';return
            if action=='Next' and k==2:
                ctl['stage']=3;paint(3,False);nb.configure(bg='#a8abb2');record['effect']='Step3_reached';return
            record['effect']='invalid_not_in_verified_sequence'
        root.deiconify();root.lift();root.update_idletasks();root.update();x,y,w,h=root.winfo_rootx(),root.winfo_rooty(),root.winfo_width(),root.winfo_height();assert(x,y,w,h)==(33,62,650,150),(x,y,w,h);owner=[x,y,x+w,y+h]
        def wait(ms):
            end=time.perf_counter_ns()+round(ms*1e6)
            while time.perf_counter_ns()<end:root.update_idletasks();root.update();time.sleep(.011)
        def native_ocr(rgb,path):
            Image.fromarray(rgb).save(path);t=time.perf_counter_ns()
            try:r=subprocess.run([str(native.TESS),str(path),'stdout','--psm','6','--dpi','96','-l','eng'],capture_output=True,encoding='utf8',errors='replace',timeout=7);return {'text':r.stdout.strip(),'rc':r.returncode,'ms':(time.perf_counter_ns()-t)/1e6}
            except Exception as e:return {'text':'','rc':None,'ms':(time.perf_counter_ns()-t)/1e6,'err':type(e).__name__}
        def observe(tag):
            a=time.perf_counter_ns();frame=src.grab(new_frame_only=True);b=time.perf_counter_ns()
            if frame is None:return None
            c=frame[y:y+h,x:x+w].copy();p=P.STATUS_REL;r=(p['x'],p['y'],p['x']+p['w'],p['y']+p['h']);Image.fromarray(c[r[1]:r[3],r[0]:r[2]]).save(C/f'{tag}-label.png');o=native_ocr(c[r[1]:r[3],r[0]:r[2]],C/f'{tag}-ocr.png');parsed=P.decode_status_from_digest_and_error(o['rc']==0,o['text']);ob=P.Observation(len(shots)+1,hashlib.sha256(c.tobytes()).hexdigest(),parsed['state']);end=time.perf_counter_ns();shots.append({'token':ob.token,'tag':tag,'state':parsed,'ocr_text':o['text'],'ocr_rc':o['rc'],'capture_ms':(b-a)/1e6,'ocr_ms':o['ms'],'observe_end_ms':(end-a)/1e6,'own_rect':owner,'actual_stage_atobserve':ctl['stage'],'frame_digest':ob.frame_digest});return ob

        # Explicit next observation/replan cycle after deliberate UI-unavailable first click, no blind replay within one token.
        # First Next from Idle and first Finish from Step3 ignored; fresh observation shows same state. Later fresh verify must still UNKNOWN, no blind automatic retry.
        sequence=[]
        def cycle(tag,quiet_ms=200,execute=True):
            start=time.perf_counter_ns();wait(quiet_ms);ob=observe(tag)
            if ob is None:
                guard.note_verdict('UNKNOWN','no_fresh_frame');return
            if ob.state=='Idle' and ctl['stage']==0 and len(ctl['clicks'])==1 and ctl['busy_remains']==1 and tag=='2-fresh-retry':
                # Simulated independent worker completing queued Step1 once after timeout, before the NEW capture token is read; no click made meanwhile.
                ctl['stage']=1;ctl['busy_remains']=0;paint(1,False);wait(130);ob=observe(tag+'-after-worker-progress')
            if ob is None:return
            decision=guard.decide(ob);act=guard.authorize(ob) if execute and decision['verdict']=='ACT' else None;e={'tag':tag,'observation_token':ob.token,'observed_state':ob.state,'decision':decision,'action':act,'observe_ms':shots[-1]['observe_end_ms'],'action_after_observation_to_end_ms':None};events.append(e)
            if act:
                # Authoritative guard consumed exactly one token. This fixture's own native Tk command sends only that authorized action.
                r=send_action(act);r['authorized_observation_token']=ob.token;r['guard_token']=guard.clicks[-1];e['click_receipt']=r;e['action_after_observation_to_end_ms']=(time.perf_counter_ns()-start)/1e6;root.update_idletasks();root.update()
            return e
        def send_action(action):
            # Retains the button-press attempt at an asynchronous unavailable state, or legitimate UI change. Same action busy may happen twice before UI clears if state-change guard rejects auto replay.
            k=ctl['stage'];ord_=len(ctl['clicks'])+1;rec={'ordinal':ord_,'button':action,'at_ns':time.monotonic_ns(),'state_stage_before':k,'intended_state_seen':states[k],'busy_attempt':True};ctl['clicks'].append(rec)
            if (action=='Next' and k in (0,1)) or(action=='Finish' and k==3):
                ctl['busy_remains']+=1;rec['effect']='ignored_busy_no_state_change';buttons[action].configure(bg='#929ca7');return rec
            if action=='Next' and k==2:
                ctl['stage']=3;paint(3,False);nb.configure(bg='#a8abb2');rec['effect']='Step3_reached';return rec
            if action=='Finish' and k==3:
                rec['effect']='unreachable busy branch';return rec
            rec['effect']='not_applied';return rec
        # Correct intended path: explicit sequential confirmed actions. At Step 1 the first Next can be busy while UI still reports Step1, so guard returns UNKNOWN, not retry until fresh worker state advances. Finish similarly.
        wait(230);cycle('0-idle-boot',0);cycle('1-idle-after-busy-click',210)
        # At this next read stage1 independent worker is allowed to finish previous Step1->Step2 before capture. Then actual verified Next moves Step2->Step3.
        assert ctl['stage']==0 and events[-1]['observed_state']=='Idle'
        ctl['stage']=1;paint(1,False);wait(150)
        # Deterministic independent timed UI worker holds progress disabled (no click), fresh Step1 verified Next -> busy no progress.
        e_step1=cycle('2-step1-first-next',180);e_still=cycle('3-step1-busy-reread',220);assert e_step1['action']=='Next' and e_still['observed_state']=='Step 1' and e_still['action'] is None and e_still['decision']['verdict']=='UNKNOWN',(e_step1,e_still)
        # Independent UI eventually makes old action effective, showing real next state; only new capture can dispatch legitimate next Step2->Step3.
        ctl['stage']=2;paint(2,False);wait(120);e_next=cycle('4-step2-verified-next',160);assert e_next['observed_state']=='Step 2' and e_next['action']=='Next';e_finish=cycle('5-step3-ready-finish',190);assert e_finish['observed_state']=='Step 3' and e_finish['action']=='Finish';e_fbusy=cycle('6-step3-busy-finish',200);assert e_fbusy['observed_state']=='Step 3' and e_fbusy['action'] is None and e_fbusy['decision']['verdict']=='UNKNOWN' and ctl['stage']==3;assert ctl['busy_remains']==3
        # Explicit completion from simulated independent worker after fault; NO finish retries during unavailable. Fresh state Done ensures final goal.
        ctl['stage']=4;paint(4,False);wait(130);e_done=cycle('7-done-first-fresh-verify',150,False);e_post=cycle('8-done-independent-postcheck',180,False);assert e_done['observed_state']=='Done' and e_done['decision']['verdict']=='SUCCESS' and e_done['action'] is None;assert e_post['observed_state']=='Done' and e_post['action'] is None and e_post['decision']['verdict']=='UNKNOWN'
        ok=ctl['stage']==4 and shots[-1]['state']['state']=='Done' and not ctl['wrong']
        result={'schema':'herness.sequence.own.r1','scope':'Own disposable Tk text and buttons, large status OCR only, geometry for button labels not OCR. Guarded synthetic dispatch routed by observed state: Next Step1->Step2->Step3, Finish only Step3 -> Done. No keyboard/mouse OS or third-party state.','task':P.contract_goal(),'owner_client_abs':owner,'geometry':{'status_rel':P.STATUS_REL,'buttons_rel':P.GEOMETRY},'observed':shots,'cycles':events,'native_clicks':ctl['clicks'],'guard_clicks':guard.clicks,'verdict_history':guard.verdicts,'final_state_observed':shots[-1]['state']['state'],'final_model_state':ctl['stage'],'success':ok,'errors':err,'scope_of_busy_injection':'Scenario-controlled own Tk widget dispatch to unavailable state ignores Next at Idle/Step1 and Finish at Step3, returning same state. No blind retries: after actual returned still state guard returns UNKNOWN and action None. Simulated independent worker completes progress later without controller clicking, using a new fresh capture token. No actual OS click latency benchmark.','timing_scope':'Cycle elapsed explicitly includes a predetermined wait before observation and the actual fresh native OCR invocation. Action dispatch labeled ms is elapsed from cycle start if any (not a precise GPU/program latency target); use trace cycles observe_ms and raw own live observation OCR/capture for component times. Not p95.' State changes when simulated UI worker later completes, then new re-observe yields recovery. Tk own Label click handlers not actual OS button disabled state; UI gray paints unavailable state.','timings':'measured wall times per observation and action end; waits explicit in event processing but excluded from pure capture/OCR numbers. Single bounded own case no p95/population performance claim.'};(E/'sequence-live.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('RESULT ok',ok,'state',ctl['stage'],'clicks',[(q['ordinal'],q['button'],q['state_stage_before'],q['effect']) for q in ctl['clicks']],flush=True);print('CYCLE',[(q['tag'],q['observation_token'],q['observed_state'],q['decision']['verdict'],q['action'],round(q['observe_ms'],1),q['action_after_observation_to_end_ms']) for q in events],flush=True);return 0 if ok else 2
    except Exception as ex:err.append(traceback.format_exc()[-1300:]);return 3
    finally:
        try:src.close()
        except Exception:pass
        if root is not None:
            try:root.destroy()
            except Exception:pass
        (E/'controller-error.json').write_text(json.dumps({'errors':err,'state':ctl,'observed':shots,'cycles':events},ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);a=ap.parse_args();Path(a.output).mkdir(parents=True,exist_ok=True);raise SystemExit(run(Path(a.output)))
