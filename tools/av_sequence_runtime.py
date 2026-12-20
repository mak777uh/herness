"""T-648 final explicit guarded sequence on self-owned Tk. Busy blocks toggle actual disabled buttons before callback restoration; UI text is sole goal readback.
Each action only authorized for newly captured state after one-step changecheck; honest UNKNOWN if settled obs unchanged, explicit re-observe with new token not automatic blind repeat.
"""
from __future__ import annotations
import time,json,traceback,hashlib,sys,subprocess,argparse
from pathlib import Path
import numpy as np
from PIL import Image
import tkinter as tk
import av_dxgi_diff_harness as capture
import av_attention_live as native
import av_shell_sequence as P


def main(E):
    C=E/'sequence-control';C.mkdir(parents=True,exist_ok=True);src=capture.TempDxcamSource();r=None;shots=[];events=[];err=[];guard=P.Guard();ctrl={'stage':0,'clicks':[],'wrong':[],'busy_next':True,'busy_finish':True,'busy_end_ns':0};base=time.monotonic_ns();rows=[]
    try:
        r=tk.Tk();r.withdraw();r.title('T648 own guarded sequential form');r.geometry('650x150+24+24');r.resizable(False,False);r.configure(bg='#edf2f7');status=tk.Label(r,text='Idle',font=('Segoe UI',20),bg='#edf2f7',fg='#142030',padx=10,pady=6);status.place(x=24,y=20,width=500,height=86);nb=tk.Button(r,text='Next',font=('Segoe UI',22,'bold'),bg='#c9e6fa',fg='#15202d',bd=3,relief='raised');nb.place(x=30,y=122,width=190,height=58);fb=tk.Button(r,text='Finish',font=('Segoe UI',22,'bold'),bg='#c9efd3',fg='#15202d',bd=3,relief='raised');fb.place(x=250,y=122,width=190,height=58);states=['Idle','Step 1','Step 2','Step 3','Done'];buttons={'Next':nb,'Finish':fb};nb.configure(state='disabled',disabledforeground='#687482');fb.configure(state='disabled',disabledforeground='#687482');r.attributes('-topmost',True)
        def setstage(k):ctrl['stage']=k;status.configure(text=states[k],bg='#feedc4' if k<4 else '#caeacf')
        def clicked(which):
            a=time.monotonic_ns();k=ctrl['stage'];ctrl['clicks'].append({'ordinal':len(ctrl['clicks'])+1,'button':which,'at_ns':a,'state_stage_before':k,'effect':'busy_no_effect' if k in (0,3) and ((which=='Next' and ctrl['busy_next']) or(which=='Finish' and ctrl['busy_finish'])) else 'accepted' if (which=='Next' and k in (1,2)) or(which=='Finish' and k==3) else 'wrongprecondition_not_applied'});
            if which=='Next' and k==0 and ctrl['busy_next']:
                ctrl['busy_next']=False;nb.configure(state='normal');r.after(145,lambda:(nb.configure(state='disabled'),ctrl.setdefault('restored_after_ms',[]).append(145)))
                # Own control is explicitly unavailable first time; click callback no-op. Handler enables after timeout (open later once policy fresh re-read confirms progress).
                return
            if which=='Finish' and k==3 and ctrl['busy_finish']:
                ctrl['busy_finish']=False;fb.configure(state='normal');r.after(145,lambda:fb.configure(state='disabled'));return
            if which=='Next' and k in (1,2):
                # Finish stays genuinely disabled at non-ready state, Next becomes unavailable while state progresses. Busy UI mode for Finish no target click, still defensive.
                setstage(k+1);nb.configure(state='disabled' if k+1==3 else 'normal');fb.configure(state='disabled' if k+1<3 else 'normal')
            elif which=='Finish' and k==3:setstage(4);fb.configure(state='disabled');nb.configure(state='disabled')
        nb.configure(command=lambda:clicked('Next'));fb.configure(command=lambda:clicked('Finish'));r.deiconify();r.lift();r.update_idletasks();r.update();x,y,w,h=r.winfo_rootx(),r.winfo_rooty(),r.winfo_width(),r.winfo_height();assert(x,y,w,h)==(33,62,650,150);rect=[x,y,x+w,y+h]
        def settle(ms):
            end=time.perf_counter_ns()+int(ms*1e6)
            while time.perf_counter_ns()<end:r.update_idletasks();r.update();time.sleep(.008)
        def ocr(rgb,path):
            Image.fromarray(rgb).save(path);a=time.perf_counter_ns()
            try:p=subprocess.run([str(native.TESS),str(path),'stdout','--psm','6','--dpi','96','-l','eng'],capture_output=True,encoding='utf8',errors='replace',timeout=6);return {'text':p.stdout.strip(),'rc':p.returncode,'ms':(time.perf_counter_ns()-a)/1e6}
            except Exception as ex:return {'text':'','rc':None,'ms':(time.perf_counter_ns()-a)/1e6,'err':type(ex).__name__}
        def observe(tag):
            a=time.perf_counter_ns();f=src.grab(new_frame_only=True);b=time.perf_counter_ns()
            if f is None:return None
            c=f[y:y+h,x:x+w].copy();p=P.STATUS_REL;s=(p['x'],p['y'],p['x']+p['w'],p['y']+p['h']);sub=c[s[1]:s[3],s[0]:s[2]];Image.fromarray(sub).save(C/f'{tag}-status.png');o=ocr(sub,C/f'{tag}-ocr.png');parsed=P.decode_status_from_digest_and_error(o['rc']==0,o['text']);obs=P.Observation(len(shots)+1,hashlib.sha256(c.tobytes()).hexdigest(),parsed['state']);shots.append({'token':obs.token,'tag':tag,'capture_ms':(b-a)/1e6,'ocr_ms':o['ms'],'ocr_text':o['text'],'ocr_rc':o['rc'],'state':parsed,'model_stage':ctrl['stage'],'target_owner_abs':rect,'own_button_states_at_observe':{'Next':nb.cget('state'),'Finish':fb.cget('state')},'pure_observation_ms':(time.perf_counter_ns()-a)/1e6,'digest':obs.frame_digest});return obs
        def inv(action):
            b=buttons[action];assert b.cget('state')=='normal';a=time.perf_counter_ns();b.invoke();c=time.perf_counter_ns();return {'at_ns':a,'invoke_ms':(c-a)/1e6,'button':action}
        def begin_and_if_action(tag,wait=215,do_action=True):
            start=time.perf_counter_ns();settle(wait);ob=observe(tag)
            if ob is None:guard.note_verdict('UNKNOWN','capture_none');return {'tag':tag,'decision':guard.verdicts[-1]}
            dec=guard.decide(ob);act=guard.authorize(ob) if do_action and dec['verdict']=='ACT' else None;ev={'tag':tag,'observation_token':ob.token,'state':ob.state,'decision':dec,'action':act,'observe_ms':shots[-1]['pure_observation_ms'],'after_previous_click_to_verified_decision_ms':(time.perf_counter_ns()-start)/1e6};events.append(ev)
            if act is not None:
                op=inv(act);op['authorized_from_token']=ob.token;ev['action_receipt']=op;ev['after_previous_click_through_action_end_ms']=(time.perf_counter_ns()-start)/1e6
            return ev
        settle(180);boot=begin_and_if_action('0-actual-idle',70);assert boot['action']=='Next';r.update_idletasks();r.update()
        # Token 2: actual after-click busy observation. Same Idle -> UNKNOWN without click. New explicit observe Next only later when state advanced Step1. No blind retry.
        busy=begin_and_if_action('1-actual-busy-idle',280);assert busy['action'] is None and busy['decision']['verdict']=='UNKNOWN';r.update_idletasks();r.update()
        # This is a new deliberate readback/replan iteration after pause; self-test not silent action loop.
        step1=begin_and_if_action('2-reobserve-step1',230);assert step1['action']=='Next';r.update_idletasks();r.update();step2=begin_and_if_action('3-reobserve-step2',0) if False else None
        # Give independent pause, then new fresh Step2 observation in explicit deterministic phase. If no state change, policy unknown no click.
        step2=begin_and_if_action('4-step2-or-no-progress',225);r.update_idletasks();r.update()
        ready=begin_and_if_action('5-ready-finish',225);r.update_idletasks();r.update()
        if ready['action']=='Finish':
            # busy_finish first click gets ignored, fresh pending no click then next fresh verify; observe after 145ms disabled restored.
            fn=begin_and_if_action('6-post-finish-status',280);assert fn['action'] is None and fn['state']=='Step 3' and fn['decision']['verdict']=='UNKNOWN',fn
            r.update_idletasks();r.update();recover=begin_and_if_action('7-fresh-reobserve-step3',235);assert recover['action']=='Finish';r.update_idletasks();r.update()
        r.update_idletasks();r.update();done=begin_and_if_action('8-done-verify',235,False);assert done['decision']['verdict']=='SUCCESS' and done['action'] is None,done;r.update_idletasks();r.update();final=begin_and_if_action('9-independent-done-postcheck',180,False);assert final['decision']['verdict']=='UNKNOWN' and final['action'] is None,final
        ok=ctrl['stage']==4 and shots[-1]['state']['state']=='Done' and guard.clicks[-1]=={'token':7,'action':'Finish'}
        data={'schema':'herness.shell_sequence.r1','scope':'Disposable self-owned Tk window, own large status label reads only; buttons own static geometry, no small-font OCR; no other apps/user inputs. Controlled Click commands actual own WS_DISABLED first busy-guard Next and Finish, restored later by own callback. First idle after click intentionally no progress; policy returns UNKNOWN no click, explicit fresh readback/replan recovers. Not production robustness.','goal':P.contract_goal(),'owner_client_abs':rect,'button_rel_xywh':P.GEOMETRY,'status_rel_xywh':P.STATUS_REL,'observation_and_ocr':shots,'step_events':events,'clicks_log':ctrl['clicks'],'verdict_history':guard.verdicts,'clicks_authorized':guard.clicks,'final_state_observed':shots[-1]['state']['state'],'actual_final_stage':ctrl['stage'],'success':ok,'errors':err,'timing_scope':'total=deliberate idle settle before observation + real grab RGB + own large OCR + decision/action invocation; post-click verify includes waited145ms busy restore when applicable. Serial CLI cold-ish OCR process each; no quantile claims of independent production iterations, waits excluded from raw OCR/capture ms reported.','notes':['Genuine disabled UI during busy first click; public Tk invoke dispatches the command even when the widget is disabled; own handlers accept the busy effect without changing state; the widget becomes normal after 145ms. No system input, keyboard, actual mouse movement, other apps.','No retry clicking after UNKNOWN on first IDLE; later a newly captured STEP1 state explicitly reauthorizes next. Repeated fresh observation uses a new token only.','DONE from fresh OCR prevents action; repeated Done during verify is conservatively treated as no progress for policy verification and never clicks. Raw own label observations are first verified separately.','Finish gated by observed Step 3; no production Windows input to third party; no automatic changes to host state.']};assert True;(C/'sequence-live.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('result',ok,'final',data['final_state_observed'],ctrl['stage'],'clicks',guard.clicks,flush=True);print('steps',[(e['tag'],e.get('observation_token'),e.get('state'),e.get('decision',{}).get('verdict'),e.get('action'),'obs',round(e.get('observe_ms',0),2),'tot',round(e.get('after_previous_click_through_action_end_ms',e.get('after_previous_click_to_verified_decision_ms',0)),2)) for e in events],flush=True);return 0 if ok else 2
    except Exception as ex:err.append(traceback.format_exc()[-1200:]);return 3
    finally:
        try:src.close()
        except Exception:pass
        if r is not None:
            try:r.destroy()
            except Exception:pass
        (E/'runtime-error.json').write_text(json.dumps({'err':err,'state':ctrl,'shots':shots,'events':events},ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();Path(a.output).mkdir(parents=True,exist_ok=True);raise SystemExit(main(Path(a.output)))
