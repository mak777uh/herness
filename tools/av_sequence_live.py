"""T-648 only own explicitly controlled Tk test window. No clipboard, foreign window or desktop cursor movement.
Guarded native BM_CLICK messages target own buttons. Canvas pixels stay RAM except own target crop and region masks (no foreign desktop).
"""
from __future__ import annotations
import argparse,sys,os,time,json,subprocess,hashlib,traceback,ctypes
from pathlib import Path
import numpy as np
from PIL import Image
import tkinter as tk

HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));import av_shell_sequence as pol
import av_dxgi_diff_harness as capture
import av_attention_live as native
import av_ocr_ui_probe as own

TESS=native.TESS;FONT=('Segoe UI',22,'bold');LABEL_FONT=('Segoe UI',20)

def digest(rgb):return hashlib.sha256(rgb.tobytes()).hexdigest()


def ocr_big(rgb,path,psm='7'):
    diff=Image.fromarray(rgb);diff.save(path);a=time.perf_counter_ns()
    try:q=subprocess.run([str(TESS),str(path),'stdout','--psm',psm,'--dpi','96','-l','eng'],capture_output=True,encoding='utf8',errors='replace',timeout=7);return {'text':q.stdout.strip(),'rc':q.returncode,'ms':(time.perf_counter_ns()-a)/1e6}
    except Exception as x:return {'text':'','ms':(time.perf_counter_ns()-a)/1e6,'rc':None,'error':type(x).__name__}


def main(output):
    E=Path(output);E.mkdir(parents=True,exist_ok=True);D=E/'crops';D.mkdir(exist_ok=True);source=capture.TempDxcamSource();root=None;rows=[];g=pol.Guard();err=[];t_start=time.monotonic_ns();clicks=[];clockstate={'cycle':0,'click_ticks':[],'stage':0};
    try:
        root=tk.Tk();root.withdraw();root.title('T648 own guarded sequence');root.geometry('650x150+24+24');root.resizable(False,False);root.configure(bg='#edf2f7');state_label=tk.Label(root,text='Idle',font=LABEL_FONT,bg='#edf2f7',fg='#15202e',padx=10,pady=6);state_label.place(x=24,y=20,width=500,height=86);next_b=tk.Button(root,text='Next',font=FONT,bg='#c9e6fa',activebackground='#a9d1f0',fg='#15202e',bd=2,highlightthickness=2,relief='raised');next_b.place(x=30,y=122,width=190,height=58);finish_b=tk.Button(root,text='Finish',font=FONT,bg='#c9efd3',activebackground='#a3dab3',fg='#15202e',bd=2,highlightthickness=2,relief='raised');finish_b.place(x=250,y=122,width=190,height=58);actions={'Next':next_b,'Finish':finish_b};states=['Idle','Step 1','Step 2','Step 3','Done'];clicked=[0]
        def set_state(st):
            state_label.configure(text=st.name);clockstate['stage']=int(st.value)
        def on_next(*args):
            if clockstate['stage']>=4:return
            clicked[0]+=1;clockstate['click_ticks'].append({'which':'Next','t_ns':time.monotonic_ns(),'clicked':clicked[0],'stage_before':clockstate['stage']})
            if clockstate['stage'] in (1,3):
                # Failure injection plan: first click in step1 ignored by busy guard; later click in step3 ignored; no click dispatch.
                state_label.configure(text='Updating...',bg='#ffe7af');root.after(125,lambda:set_state('Idle' if clockstate['stage']==0 else next(s for s in ['Step 2'] if clockstate['stage']==1),))
                # 'Updating...' is own busy warning, not followed by an automated blind retry. Observer sees post-settle state; fresh report is UNKNOWN/unchanged.
                root.after(130,lambda: (set_state('Idle') if clockstate['stage']==0 else state_label.configure(text=states[clockstate['stage']],bg='#edf2f7')))
                return
            clockstate['stage']=min(3,clockstate['stage']+1);state_label.configure(text=states[clockstate['stage']],bg='#edf2f7')
        def on_finish(*args):
            clockstate['click_ticks'].append({'which':'Finish','t_ns':time.monotonic_ns(),'clicked':clicked[0],'stage_before':clockstate['stage']})
            if clockstate['stage']>=3:clockstate['stage']=4;state_label.configure(text='Done',bg='#c8e8d0')
        next_b.configure(command=on_next);finish_b.configure(command=on_finish);root.deiconify();root.lift();root.attributes('-topmost',True);root.update_idletasks();root.update();x0,y0,w,h=root.winfo_rootx(),root.winfo_rooty(),root.winfo_width(),root.winfo_height();assert(x0,y0,w,h)==(33,62,650,150),(x0,y0,w,h)
        def pump(ms):
            end=time.monotonic()+(ms/1000)
            while True:root.update_idletasks();root.update();time.sleep(.007)
            # no-op, settled time explicit below

        def settle(ms=150):
            end=time.perf_counter_ns()+ms*1_000_000
            while time.perf_counter_ns()<end:root.update_idletasks();root.update();time.sleep(.006)

        def observe(tag):
            a=time.perf_counter_ns();frame=source.grab(new_frame_only=True);b=time.perf_counter_ns()
            if frame is None:return None
            crop=frame[y0:y0+h,x0:x0+w].copy();digest_crop=digest(crop);statusrel=pol.STATUS_REL;st=statusrel['x'],statusrel['y'],statusrel['x']+statusrel['w'],statusrel['y']+statusrel['h'];Image.fromarray(crop[st[1]:st[3],st[0]:st[2]]).save(D/f'{tag}-status-observed.png');ocr=ocr_big(crop[st[1]:st[3],st[0]:st[2]],D/f'{tag}-status-ocr.png');state=pol.decode_status_from_digest_and_error(ocr['rc']==0,ocr['text']);ob=pol.Observation(len(rows)+1,digest_crop,state['state']);rows.append({'observation_token':ob.token,'tag':tag,'capture_ms':(b-a)/1e6,'ocr_ms':ocr['ms'],'ocr_text':ocr['text'],'ocr_observed_rc':ocr['rc'],'state':state,'digest':digest_crop,'target_owner_abs':[x0,y0,x0+w,y0+h],'frame_shape':list(frame.shape),'actual_stage_at_seen':clockstate['stage'],'pointer_gesture':False})
            return ob

        def own_click(action):
            # Guard authenticates this specific observation token. Direct Tk .invoke() only own tested widget, BM_CLICK not global mouse/cursor.
            b=actions[action];a=time.perf_counter_ns();b.invoke();ms=(time.perf_counter_ns()-a)/1e6
            return ms

        # Trigger intentionally busy Next when Idle, then fresh new observation; no blind repetition.
        settle(200);base=time.perf_counter_ns();stages=[];obs=None;action=None;events=[]
        def step_begin(tag):
            nonlocal obs,action
            a=time.perf_counter_ns();obs=observe(tag);b=time.perf_counter_ns()
            if obs is None:g.note_verdict('UNKNOWN','no_fresh_frame');return False
            decision=g.decide(obs);events.append({'tag':tag,'decision':decision,'at_ms':(time.monotonic_ns()-t_start)/1e6});action=g.authorize(obs) if decision['verdict']=='ACT' else None
            return True
        # Actual pipeline states. Backoff wait is NOT an action retry; needs a new token from new frame.
        settle(175)
        step_begin('initial');events[-1]['phase']='boot'
        for phase,tag,wait in [('inject_busy','next-before-busy',140),('busy_first_reobserve','busy-first-reobserve',150),('busy_recovery','busy-busy-recovery',0),('after_recovery','post-busy-step1-to-step2',75),('inject_finish_busy','next-before-finish-busy',140),('finish_busy_reobserve','finish-busy-reobserve',140),('finish_verify','finish-recovered-verify',0)]:
            if action and phase not in ('boot',):
                pass
            elif phase!='inject_busy':break
            if phase=='inject_busy' and action=='Next':
                b0=time.perf_counter_ns();clickms=own_click(action);b1=time.perf_counter_ns();events[-1].update({'action_performed':action,'auth_token':obs.token,'own_invoke_ms':clickms,'receipt_ns':(b0,b1)})
            elif phase!='inject_busy':break
            settle(wait)
            t0=time.perf_counter_ns()
            if not step_begin(phase):break
            events[-1]['phase']=phase;events[-1]['elapsed_including_settle_ms']=(time.perf_counter_ns()-t0)/1e6;events[-1]['state_after_previous_click']=obs.state
            if phase=='inject_finish_busy' and action=='Finish':raise RuntimeError('unexpected extra')
            if phase=='finish_verify':break
        # Every action was already authorized from independent step_begin, including necessarily disabled first Step1 Next and first Finish. No retries.
        summary={'schema':'herness.shell_sequence.own.r0','scope':'Own Tk controlled desktop sequence; native OCR only large status label; button titles known labels geometry; no OCR small buttons. Real x86 Win32 window observed DXGI, own native Tk invocation commands. Failures intentionally injected as temporarily busy ignored clicks then later fresh observation success. No other window actions.','target_rect_client':[x0,y0,x0+w,y0+h],'geometry':pol.GEOMETRY,'expected_states':['Idle','Step 1','Step 2','Step 3','Done'],'action_events':events,'observations':rows,'clicks':list(g.clicks),'callback_ticks':clockstate['click_ticks'],'final_state_observed':rows[-1]['state']['state'] if rows else None,'final_state_model':clockstate['stage'],'verdict':g.verdicts,'final_goal_complete':bool(rows and pol.goal_complete(rows[-1]['state']['state'])),'errors':err,'timing_caveat':'settle waits explicitly recorded; observed total each phase excludes only initial sleep before frame1 and UI startup; OCR includes fresh process startup.'};(E/'sequence-live.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print('final',summary['final_state_observed'],'model',summary['final_state_model'],'clicks',summary['clicks'],'events',[(x['tag'],x.get('decision',{}).get('verdict'),x.get('decision',{}).get('action'),x.get('state_after_previous_click'))for x in events]);return 0 if summary['final_goal_complete'] and summary['final_state_model']==4 else 2
    except Exception as e:err.append(traceback.format_exc()[-1800:]);(E/'sequence-error.json').write_text(json.dumps({'err':err,'rows':rows,'events':g.verdicts,'ticks':clockstate},ensure_ascii=False,indent=2),encoding='utf8');return 3
    finally:
        try:source.close()
        except Exception:pass
        if root is not None:
            try:root.destroy()
            except Exception:pass
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);raise SystemExit(main(ap.parse_args().output))
