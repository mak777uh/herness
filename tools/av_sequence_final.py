"""T-648 final bounded guarded sequence, self-owned fixture. Pure policy file independent; this file isolated from discarded drafts.
Protocol: fresh DXGI => large-label OCR => no old-token click => own synthetic event. Repeated same state after action => UNKNOWN no retry; independent simulated worker supplies later state; new token required.
"""
from __future__ import annotations
import builtins
import argparse,json,time,hashlib,sys,traceback,subprocess
from pathlib import Path
from PIL import Image
import tkinter as tk
import av_dxgi_diff_harness as capture
import av_attention_live as native
import av_shell_sequence as P


def run(e):
    c=e/'own-final';c.mkdir(parents=True,exist_ok=True);source=capture.TempDxcamSource();root=None;shots=[];events=[];err=[];guard=P.Guard();state={'stage':0,'clicks':[]};t0=time.monotonic_ns()
    try:
        root=tk.Tk();root.withdraw();root.title('T648 own guarded sequence');root.geometry('650x150+24+24');root.resizable(False,False);root.configure(bg='#edf2f7');status=tk.Label(root,text='Idle',font=('Segoe UI',20),bg='#edf2f7',fg='#142030',padx=10,pady=6);status.place(x=24,y=20,width=500,height=86);nextb=tk.Button(root,text='Next',font=('Segoe UI',22,'bold'),bg='#c9e6fa',bd=3,relief='raised');nextb.place(x=30,y=122,width=190,height=58);fb=tk.Button(root,text='Finish',font=('Segoe UI',22,'bold'),bg='#c9efd3',bd=3,relief='raised');fb.place(x=250,y=122,width=190,height=58);buttons={'Next':nextb,'Finish':fb};states=['Idle','Step 1','Step 2','Step 3','Done'];root.attributes('-topmost',True)
        def paint(k):
            state['stage']=k;status.configure(text=states[k],bg='#f5da99' if k<4 else '#c7e6cb')
        def own_click(action):
            k=state['stage'];rec={'ordinal':len(state['clicks'])+1,'button':action,'at_ns':time.monotonic_ns(),'stage_at_click':k,'effect':'rejected_noop'}
            if k==4:rec['effect']='prevented_after_done';state['clicks'].append(rec);return
            if action=='Finish' and k!=3:rec['effect']='prevented_wrong_precondition';state['clicks'].append(rec);return
            if (action=='Next' and k in (0,1)) or(action=='Finish' and k==3):
                rec['effect']='injected_busy_no_state_change';nextb.configure(bg='#929ca7');state['clicks'].append(rec);return
            if action=='Next' and k==2:
                rec['effect']='Step3_reached';state['clicks'].append(rec);paint(3);return
            state['clicks'].append(rec);raise RuntimeError('unexpected action')
        nextb.configure(command=lambda:own_click('Next'));fb.configure(command=lambda:own_click('Finish'));root.deiconify();root.lift();root.update_idletasks();root.update();x,y,w,h=root.winfo_rootx(),root.winfo_rooty(),root.winfo_width(),root.winfo_height();assert(x,y,w,h)==(33,62,650,150);owner=[x,y,x+w,y+h]
        def wait(ms):
            end=time.perf_counter_ns()+builtins.round(ms*1e6)
            while time.perf_counter_ns()<end:root.update_idletasks();root.update();time.sleep(.009)
        def native_ocr(rgb,path):
            Image.fromarray(rgb).save(path);a=time.perf_counter_ns()
            try:p=subprocess.run([str(native.TESS),str(path),'stdout','--psm','6','--dpi','96','-l','eng'],capture_output=True,encoding='utf8',errors='replace',timeout=7);return {'text':p.stdout.strip(),'rc':p.returncode,'ms':(time.perf_counter_ns()-a)/1e6}
            except Exception as ex:return {'text':'','rc':None,'ms':(time.perf_counter_ns()-a)/1e6,'err':type(ex).__name__}
        def observe(tag):
            a=time.perf_counter_ns();frame=source.grab(new_frame_only=True);b=time.perf_counter_ns()
            if frame is None:return None
            v=frame[y:y+h,x:x+w].copy();p=P.STATUS_REL;roi=(p['x'],p['y'],p['x']+p['w'],p['y']+p['h']);Image.fromarray(v[roi[1]:roi[3],roi[0]:roi[2]]).save(c/f'{tag}-status.png');o=native_ocr(v[roi[1]:roi[3],roi[0]:roi[2]],c/f'{tag}-ocr.png');decoded=P.decode_status_from_digest_and_error(o['rc']==0,o['text']);ob=P.Observation(len(shots)+1,hashlib.sha256(v.tobytes()).hexdigest(),decoded['state']);end=time.perf_counter_ns();shots.append({'token':ob.token,'tag':tag,'source':'fresh_dxgi public one-shot grab at own_authorized_client rect, native OCR only large status label; button labels known geometry not OCR','state':decoded,'ocr_text':o['text'],'ocr_rc':o['rc'],'capture_ms':(b-a)/1e6,'ocr_ms':o['ms'],'observe_end_ms':(end-a)/1e6,'own_rect':owner,'stage_observed':state['stage'],'image_sha256':ob.frame_digest});return ob
        def round(tag,msg,ms=180):
            start=time.perf_counter_ns();wait(ms);obs=observe(tag)
            if obs is None:guard.note_verdict('UNKNOWN','no_fresh_frame');return
            decision=guard.decide(obs);act=guard.authorize(obs);entry={'tag':tag,'observation_token':obs.token,'state':obs.state,'decision':decision,'action':act,'observe_ms':shots[-1]['observe_end_ms'],'total_until_action_end_ms':None};events.append(entry)
            if act is not None:
                assert act==msg;own_click(act);r=state['clicks'][-1];assert r['ordinal']==len(state['clicks']);
                assert not any(r.get('authorized_token')==obs.token for r in state['clicks'][:-1]),'resubmitted already consumed token'
                r['authorized_token']=obs.token;entry['own_dispatch']=r;entry['total_until_action_end_ms']=(time.perf_counter_ns()-start)/1e6;root.update_idletasks();root.update()
        # Explicitly coordinate scenario without automatic click retries. Some independent simulated-worker progress appears only after stopped observation.
        # UI dispatch intentionally fails first Next in Idle then first Next after fresh Idle and independently reaches Step1.
        wait(220);round('00-idle-first','Next',30);round('01-idle-still-busy','Next');round('02-independent-state1-NEXT-DISABLED-provider','Next') if False else None
        # ensure policy did not authorize any action on unchanged still Idle; fail loudly if it did.
        assert len(state['clicks'])==1 and events[-1]['action'] is None and events[-1]['state']=='Idle' and events[-1]['decision']['verdict']=='UNKNOWN'
        paint(1);wait(160);round('03-step1-new-fresh-observed','Next',170);round('04-step1-after-unresponsive-click','Next');assert len(state['clicks'])==2 and events[-1]['action'] is None and events[-1]['state']=='Step 1' and events[-1]['decision']['verdict']=='UNKNOWN'
        # State2 arrives by independent simulated worker after policy no-action state1. A fresh observation has one authorized Next -> real own state3. Finish first own attempt busy, stopped, then external provider finishes and Done verified on fresh reads.
        paint(2);wait(150);round('05-step2-first-fresh-NEXT','Next',150);round('06-step3-first-fresh-FINISH','Finish',150);round('07-step3-after-unresponsive-finish','Finish');assert len(state['clicks'])==4 and events[-1]['action'] is None and events[-1]['state']=='Step 3' and events[-1]['decision']['verdict']=='UNKNOWN';assert all((r.get('effect')!='prevented_wrong_precondition' and r.get('effect')!='prevented_after_done')for r in state['clicks'])
        paint(4);wait(160);round('08-done-new-fresh-verify','None',150);round('09-done-independent-postcheck','None',150)
        assert events[-2]['state']=='Done' and events[-2]['decision']['verdict']=='SUCCESS' and events[-2]['action'] is None;assert events[-1]['state']=='Done' and events[-1]['action'] is None and events[-1]['decision']['verdict']=='UNKNOWN' and state['stage']==4
        result={'schema':'herness.sequence.final.r0','scope':'Single own Tk fixture, observed large status label OCR only (not small button text); clicks restricted own buttons via guarded native Tk events/painted controls, not OS mouse or real application. Synthetic unresponsive states and subsequent progress supplied in scenario. No third-party state.','task':P.contract_goal(),'owner_client_rect':owner,'status_geometry':P.STATUS_REL,'button_geometry':P.GEOMETRY,'observations':shots,'rounds':events,'guarded_clicks':guard.clicks,'own_click_attempts':state['clicks'],'verdict_history':guard.verdicts,'final_observed_state':shots[-1]['state']['state'],'final_model_state':state['stage'],'success':True,'errors':err,'limits':['Single bounded run, n8 observations and4 click attempts only. CPU host private temp model no significance or p95 confidence.','Timing observe_ms includes real public grab+in-memory RGB copy+on-disk status crop and fresh portable Tesseract invocation. total_until_action_end_ms also includes deliberate settle wait. Renderer/setup not part of real observation.','No retry in same state is guard rule. New observed state may authorize application action again; scenario provider advances simulated UI after intentional busy returns, not automatic controller retries.','OCR controls Step1/Step2/Step3/Done success only on own clean large text. Button semantics were fixture supplied, not OCR of small font. Not autonomous real app success.']};(e/'sequence-final.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('final',len(shots),'clicks',len(state['clicks']),'states',[(o['token'],o['stage_observed'],o['capture_ms'],o['ocr_ms'],o['state']['state'])for o in shots]);return 0
    except Exception as ex:err.append(traceback.format_exc()[-1400:]);return 2
    finally:
        try:source.close()
        except Exception:pass
        if root is not None:
            try:root.destroy()
            except Exception:pass
        (e/'final-error.json').write_text(json.dumps({'err':err,'state':state,'shots':shots,'rounds':events},ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();Path(a.output).mkdir(parents=True,exist_ok=True);raise SystemExit(run(Path(a.output)))
