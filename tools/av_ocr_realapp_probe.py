"""T-606 own-launched disposable native WinForms window -> screenshot -> OCR measurement. NOT a general app capture tool.

Only an explicit HWND returned by a WinForms object created and painted in this same Python process is accepted.
No foreign HWND enumeration, screenshots of unrelated apps, user actions, file changes outside scratch, launching shell commands,
execution of OCR as commands, or model calls. Dry mode prints planned actions only. Windows + local .NET Framework/Tk not required.
"""
from __future__ import annotations
import argparse
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import hashlib
import json
import os
import statistics
import subprocess
import sys
import time
import traceback
sys.path.insert(0,str(Path(__file__).resolve().parent))
from av_ocr_ui_probe import copy_owned_client,sha
from av_ocr_metrics import observe

PLAN={'schema':'agentview.ocr-realapp.r0','steps':['start one own disposable WinForms fixture (known static caption/unlabeled editable box/real Button)','read own generated handle from same object','PrintWindow client area with own GDI renderer','save actual pixels and run native Tesseract on original PNG','receipt/time/format metrics, destroy owned fixture'],'no_external_or_user_documents':True}


def run(args):
    if sys.platform!='win32':raise RuntimeError('Windows required')
    sys.path.insert(0,str(args.include_temp))
    from PIL import Image,ImageStat
    # Actual Windows Forms window class and Button from local .NET Framework; editable edit is real WM_SETTEXT-less demo text.
    import clr
    clr.AddReference('System.Windows.Forms')
    clr.AddReference('System.Drawing')
    from System.Windows.Forms import Application,Form,Label,TextBox,Button,FormBorderStyle,DockStyle,Color,MessageBox,DialogResult
    from System.Drawing import Point,Size,Color as DColor
    native=args.engine.resolve()
    if not native.is_file() or native.name.lower()!='tesseract.exe' or not (native.parent/'tessdata'/'eng.traineddata').is_file():raise ValueError('explicit native engine path with local eng traineddata required')
    if args.repeats<1:raise ValueError('repeats>0 required')
    args.output.mkdir(parents=True,exist_ok=True)
    result={'schema':'agentview.ocr-realapp.r0','status':'RUNNING','scope':'One own fresh WinForms instance in process session; client pixels only, NOT OS title bar or other app or dialog. No input or file/save tests, test Save intentionally not called.','reference':{'title':'AV Own Invoice','label':'Export saved. Invoice 2026.','edit':'Reference INV-0420. Total $27.00','button':'Save'},'environment':{'python':sys.version.split()[0],'pillow':Image.__version__,'native_name':native.name,'native_sha256':sha(native),'eng_fingerprint':sha(native.parent/'tessdata'/'eng.traineddata'),'cli':'tesseract.exe PNG stdout -l eng --oem 3 --psm 3','ms_scope':'native CLI Popen+communicate per repeated invocation excluding warmups, fixture initialization, screenshot capture/PNG/hash, dependencies, and metric calculation. No cross-library timing conclusions.'},'capture':None,'samples':[]}
    def save():
        path=args.output/'realapp-results.json';tmp=path.with_suffix('.json.tmp');tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(tmp,path)
    form=None
    try:
        form=Form()
        form.StartPosition=1  # own process form, no foreign app activation or mouse positioning
        form.Text=result['reference']['title'];form.ClientSize=Size(600,178);form.BackColor=Color.FromArgb(238,243,248)  # default form font until actual controls assigned below
        form.FormBorderStyle=FormBorderStyle.FixedSingle;form.MaximizeBox=False;form.MinimizeBox=False
        # Controls are real native windows; no picture boxes, labels painted from stored PNG, or fake system text results.
        lbl=Label();lbl.Name='invoice_caption';lbl.Text=result['reference']['label'];lbl.AutoSize=False;lbl.Location=Point(24,18);lbl.Size=Size(545,38);newfont=__import__('System.Drawing').Font('Segoe UI',17,1);lbl.Font=newfont
        edit=TextBox();edit.Name='order_reference';edit.Text=result['reference']['edit'];edit.Location=Point(24,65);edit.Size=Size(455,34);edit.Font=newfont
        btn=Button()
        btn.Name='save_control'
        btn.Text=result['reference']['button']
        btn.Location=Point(24,113)
        btn.Size=Size(102,36)
        btn.Font=edit.Font
        # Intentionally no form.AcceptButton or event handlers; Save stays inert.
        for control in [lbl,edit,btn]:form.Controls.Add(control)
        form.Show();Application.DoEvents();time.sleep(.06);Application.DoEvents()
        if not form.IsHandleCreated or not btn.Handle:raise RuntimeError('WinForms could not instantiate own controls')
        hwnd=int(form.Handle.ToInt64());type_objects=[form.GetType().FullName,lbl.GetType().FullName,edit.GetType().FullName,btn.GetType().FullName]
        observed={'title':form.Text,'client_size':[form.ClientSize.Width,form.ClientSize.Height],'native_handle':hwnd,'own_handle':True,'window_class':type_objects[0],'controls':[{'kind':type_objects[i],'name':[lbl,edit,btn][i-1].Name,'text':[lbl,edit,btn][i-1].Text,'visible':bool([lbl,edit,btn][i-1].Visible)} for i in [1,2,3]],'dpi':form.DeviceDpi}
        result['form_observed']=observed
        image,cap=copy_owned_client(hwnd,'printwindow',Image);result['capture']=cap
        if image is None or not cap.get('returned') or cap.get('error'):raise RuntimeError('OWN_FORM_PRINTWINDOW_CHALLENGE_OR_FAIL '+str(cap))
        rgb=image.convert('RGB');cap['rgb_extrema']=rgb.getextrema();cap['uniform']=all(a==b for a,b in cap['rgb_extrema']);cap['distinct_rgb_values']=len(rgb.getcolors(maxcolors=rgb.width*rgb.height) or []);cap['channel_mean']=[round(float(x),4) for x in ImageStat.Stat(rgb).mean]
        if cap['uniform']:raise RuntimeError('OWN_FORM_PRINTWINDOW_UNIFORM NOT_MEASURED')
        # Positive outcome pixel control: Window pixels actually contain a dark/high-contrast shape, hash identifies retained capture.
        path=args.output/'own-winforms.png';rgb.save(path,'PNG');digest=sha(path);result['capture'].update({'png':path.name,'png_sha256':digest,'size':list(rgb.size)})
        def cli():
            if sha(path)!=digest:raise RuntimeError('OWN_CAPTURE_CHANGED_BEFORE')
            start=time.perf_counter_ns()
            with subprocess.Popen([str(native),str(path),'stdout','-l','eng','--oem','3','--psm','3'],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc:
                outb,errb=proc.communicate(timeout=40)
            ms=(time.perf_counter_ns()-start)/1e6
            if proc.returncode:raise RuntimeError('tesseract return='+str(proc.returncode)+' '+errb.decode('utf8','replace')[:160])
            if sha(path)!=digest:raise RuntimeError('OWN_CAPTURE_CHANGED_DURING')
            return outb.decode('utf8','replace'),errb.decode('utf8','replace'),ms
        for _ in range(args.warmups):cli()
        for i in range(args.repeats):
            text,err,ms=cli();ref=result['reference'];scoring={'label':observe(ref['label'],text),'edit':observe(ref['edit'],text),'button':observe(ref['button'],text),'visible_text_concat':observe(' '.join([ref['label'],ref['edit'],ref['button']]),text)}
            result['samples'].append({'repeat':i+1,'ms':ms,'raw_stdout':text,'raw_hex':text.encode('utf-8').hex(),'scoring_raw_component':scoring,'stderr_sample':err});(args.output/f'realapp-{i+1}.txt').write_bytes(text.encode('utf-8'))
        times=[s['ms'] for s in result['samples']];result['summary']={'n':len(times),'min_ms':min(times),'median_ms':statistics.median(times),'max_ms':max(times),'raw_stdout_all_equal':len({s['raw_stdout'] for s in result['samples']})==1,'empty':all(not s['raw_stdout'] for s in result['samples'])};result['status']='MEASURED_OWN_WINFORMS_CAPTURE';save();return 0
    except Exception as ex:
        result['status']='OCR_UNAVAILABLE_UI_PROBE_ERROR';result['detail']=type(ex).__name__+': '+str(ex)[:250];result['traceback']=traceback.format_exc()[-1800:];save();return 20
    finally:
        try:
            if form is not None:form.Close();form.Dispose()
        except Exception:pass


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--engine',type=Path,required=True);p.add_argument('--include-temp',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--repeats',type=int,default=3);p.add_argument('--warmups',type=int,default=1);p.add_argument('--plan',action='store_true');a=p.parse_args(argv)
    if a.plan:print(json.dumps(PLAN));return 0
    return run(a)
if __name__=='__main__':raise SystemExit(main())
