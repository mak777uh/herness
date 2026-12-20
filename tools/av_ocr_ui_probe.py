"""T-596 own disposable Tk window captured to actual pixels, OCR via explicit Tesseract CLI. No external apps/input/network.

Windows Python 3 + ctypes + Tk; Pillow/tesseract must be an explicitly supplied temp payload. Read the report before running.
PrintWindow is the verified route. If it returns uniform pixels no OCR is substituted. BitBlt is only a diagnostic comparison.
The primary code path intentionally uses no user mouse/keyboard actions, external HWND lookup, activation or background capture.
"""
from __future__ import annotations
import argparse
import ctypes as c
from ctypes import wintypes as w
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time
import traceback

try:
    from av_ocr_metrics import observe
except ImportError:
    from tools.av_ocr_metrics import observe

TITLE='AV OCR probe'; LABEL='Export saved. Invoice 2026.'; BUTTON='Save'
WIDTH=640; HEIGHT=204
PW_RENDERFULLCONTENT=2
DIB_RGB_COLORS=0
BI_RGB=0


class Header(c.Structure):
    _fields_=[('biSize',w.DWORD),('biWidth',w.LONG),('biHeight',w.LONG),('biPlanes',w.WORD),('biBitCount',w.WORD),('biCompression',w.DWORD),('biSizeImage',w.DWORD),('biXPelsPerMeter',w.LONG),('biYPelsPerMeter',w.LONG),('biClrUsed',w.DWORD),('biClrImportant',w.DWORD)]


class DIB(c.Structure):
    _fields_=[('bmiHeader',Header),('bmiColors',w.DWORD*3)]


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for data in iter(lambda:stream.read(1048576),b''):h.update(data)
    return h.hexdigest()


def copy_owned_client(hwnd, method, Image):
    """Read client pixels with GDI only from the self-created Tk HWND passed in. Raw BGRX hash records original buffer."""
    if sys.platform!='win32' or method not in {'printwindow','bitblt'}:raise ValueError('Windows GDI and verified methods only')
    u=c.WinDLL('user32',use_last_error=True);g=c.WinDLL('gdi32',use_last_error=True)
    u.PrintWindow.argtypes=[w.HWND,w.HDC,w.UINT];u.PrintWindow.restype=w.BOOL
    u.GetWindowDC.argtypes=[w.HWND];u.GetWindowDC.restype=w.HDC
    u.GetClientRect.argtypes=[w.HWND,c.POINTER(w.RECT)];u.GetClientRect.restype=w.BOOL
    u.ReleaseDC.argtypes=[w.HWND,w.HDC];u.ReleaseDC.restype=c.c_int
    g.CreateCompatibleDC.argtypes=[w.HDC];g.CreateCompatibleDC.restype=w.HDC
    g.DeleteDC.argtypes=[w.HDC];g.DeleteDC.restype=w.BOOL
    g.CreateDIBSection.argtypes=[w.HDC,c.POINTER(DIB),w.UINT,c.POINTER(c.c_void_p),w.HANDLE,w.DWORD];g.CreateDIBSection.restype=w.HBITMAP
    g.SelectObject.argtypes=[w.HDC,w.HGDIOBJ];g.SelectObject.restype=w.HGDIOBJ
    g.DeleteObject.argtypes=[w.HGDIOBJ];g.DeleteObject.restype=w.BOOL
    g.BitBlt.argtypes=[w.HDC,c.c_int,c.c_int,c.c_int,c.c_int,w.HDC,c.c_int,c.c_int,w.DWORD];g.BitBlt.restype=w.BOOL
    g.GdiFlush.restype=w.BOOL
    rect=w.RECT();u.GetClientRect(hwnd,c.byref(rect));width=rect.right-rect.left;height=rect.bottom-rect.top
    if not (1<=width<=4096 and 1<=height<=4096):return None,{'method':method,'returned':None,'error':'invalid own client bounds '+str([width,height]),'raw_rect':[width,height]}
    bmi=DIB();header=bmi.bmiHeader;header.biSize=c.sizeof(Header);header.biWidth=width;header.biHeight=-height;header.biPlanes=1;header.biBitCount=32;header.biCompression=BI_RGB
    src_window_dc=u.GetWindowDC(hwnd);mem=None;bmp=None;data={'method':method,'raw_rect':[width,height],'calls':[]}
    try:
        if not src_window_dc:return None,{**data,'error':'GetWindowDC='+str(c.get_last_error())}
        mem=g.CreateCompatibleDC(src_window_dc);bits=c.c_void_p()
        if not mem:return None,{**data,'error':'CreateCompatibleDC='+str(c.get_last_error())}
        bmp=g.CreateDIBSection(src_window_dc,c.byref(bmi),DIB_RGB_COLORS,c.byref(bits),None,0)
        if not bmp or not bits:return None,{**data,'error':'CreateDIBSection='+str(c.get_last_error())}
        g.SelectObject(mem,bmp)
        if method=='printwindow':
            returned=False
            for j in range(3):
                c.set_last_error(0);returned=bool(u.PrintWindow(hwnd,mem,PW_RENDERFULLCONTENT));error=c.get_last_error();data['calls'].append({'attempt':j+1,'returned':returned,'last_error':error})
                if returned:break
                if j<2:time.sleep(.075)
            data['returned']=returned
        else:
            # BitBlt from own window DC, explicit client origin. SRCCOPY=0x00CC0020, no desktop GetDC(0).
            source=g.CreateCompatibleDC(src_window_dc);data['source_offset']=[rect.left,rect.top]
            try:
                c.set_last_error(0);returned=bool(g.BitBlt(mem,0,0,width,height,source,rect.left,rect.top,0x00CC0020));error=c.get_last_error()
                data['calls'].append({'attempt':1,'returned':returned,'last_error':error});data['returned']=returned
            finally:g.DeleteDC(source)
        if not g.GdiFlush():data['flush_returned_false']=True
        raw=c.string_at(bits,width*height*4)
        data['raw_sha256']=hashlib.sha256(raw).hexdigest()
        return Image.frombuffer('RGB',(width,height),raw,'raw','BGRX',0,1).copy(),data
    except (ValueError,OSError) as exc:
        return None,{**data,'error':type(exc).__name__+': '+str(exc)}
    finally:
        if bmp:g.DeleteObject(bmp)
        if mem:g.DeleteDC(mem)
        u.ReleaseDC(hwnd,src_window_dc)


def run(args):
    if sys.platform!='win32':raise RuntimeError('this self-owned Win32 renderer requires Windows')
    native=args.engine.resolve()
    if native.name.lower()!='tesseract.exe' or not native.is_file() or not (native.parent/'tessdata'/'eng.traineddata').is_file():raise ValueError('explicit temp Tesseract and eng data needed')
    if args.repeats<1 or args.warmups<0:raise ValueError('repeats positive; warmups nonnegative')
    methods=list(args.methods)
    if args.print_only:methods=['printwindow']
    if args.grab_only:methods=['grab']
    if not methods or any(m not in {'printwindow','bitblt','grab'} for m in methods):raise ValueError('unsupported capture method')
    sys.path.insert(0,str(args.include_temp))
    from PIL import Image,ImageStat,ImageGrab
    import tkinter as t
    from tkinter import ttk
    args.output.mkdir(parents=True,exist_ok=True)
    version=subprocess.run([str(native),'--version'],capture_output=True,timeout=15,check=True).stdout.decode('utf-8','replace').splitlines()[0].strip()
    params={'python':platform.python_version(),'pillow':Image.__version__,'native_version':version,'native_sha256':sha(native),'eng_tessdata_sha256':sha(native.parent/'tessdata'/'eng.traineddata'),'cli_arguments':['stdout','-l','eng','--oem','3','--psm','3'],'normalization':'none','timeout_s':60}
    refs={'title':TITLE,'label':LABEL,'button':BUTTON,'label_reference':LABEL,'all_visible_text_reference':f'{TITLE} {LABEL} {BUTTON}'}
    result={'schema':'agentview.ocr-ui-probe.r0','status':'CAPTURED_AND_OCR_PENDING','allowed_process':os.getpid(),'scope':'only a disposable own Tk Toplevel. Only its handle sourced from root.winfo_id is passed to capture; transient visible during own grid/layout; no input injection or real application. Window title is an Tk caption, not part of client pixels.','native_window':{'title':TITLE,'label':LABEL,'button':BUTTON},'reference':refs,'environment':params,'timing_scope':'per invocation includes native CLI Popen+communicate, excludes engine/Pillow startup, warmup, PNG hashing, pre-open, image capture/rendering.','methods':{},
            'limitations':'Reads one own standard Tk window on an interactive console, no real app/UIA/dpi matrix/runtime coverage; whitespace/control chars count as edits and absent title/button is not a universal recall guarantee. Grayscale/normalized comparison not performed; no title claim without OCR samples.'}
    root=t.Tk();root.withdraw()
    def write_result():
        field=args.output/'ui-ocr-measurement.json';tmp=field.with_suffix('.json.tmp');tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(tmp,field)
    try:
        root.title(TITLE);root.geometry(f'{WIDTH}x{HEIGHT}+32+32');root.resizable(False,False);root.configure(bg='#edf2f7')
        try:root.tk.call('tk','scaling',4/3)
        except t.TclError:pass
        label=t.Label(root,text=LABEL,font=('Segoe UI',22,'bold'),foreground='#111827',background='#edf2f7',padx=20,pady=22)
        label.pack(anchor='w',padx=20,pady=(16,8))
        # No simulated click/keypress. Optional fixture-only command does not perform saving, so all evidence is non-mutating UI fixture.
        button=t.Button(root,text=BUTTON,font=('Segoe UI',12),foreground='#111827',background='#ffffff',command=lambda:None,padx=6,pady=2)
        button.pack(anchor='w',padx=24,pady=(0,12))
        root.update_idletasks();root.deiconify();root.lift()
        for _ in range(6):root.update_idletasks();root.update();time.sleep(.025)
        root.update_idletasks();root.update()
        hwnd=root.winfo_id();u=c.WinDLL('user32',use_last_error=True);u.GetDpiForWindow.argtypes=[w.HWND];u.GetDpiForWindow.restype=w.UINT
        k=c.windll.kernel32;session=w.DWORD();pid=w.DWORD(os.getpid());k.ProcessIdToSessionId(pid,c.byref(session))
        result['native_window'].update({'root_pid':pid.value,'hwnd':hwnd,'session_id':session.value,'tk_version':str(root.tk.call('info','patchlevel')),'dpi':u.GetDpiForWindow(hwnd),'size_at_capture':[root.winfo_width(),root.winfo_height()],'root_screen':[root.winfo_rootx(),root.winfo_rooty()],'label_class':label.winfo_class(),'button_class':button.winfo_class(),'label_widget':str(label.cget('text')),'button_widget':str(button.cget('text')),'title_widget':root.title(),'font_actual':str(label.cget('font')),'button_bbox_xywh':[button.winfo_x(),button.winfo_y(),button.winfo_width(),button.winfo_height()],'label_bbox_note':'No independent label rectangle measured; visible text read from captured pixels'})
        # Pixel evidence is captured, not manually rasterized text. No screen/handle enumeration, injection or persistent settings.
        with Image.open(args.output/'ui-printwindow.png') as evidence_image:
            evidence_image.load(); source_digest=sha(args.output/'ui-printwindow.png')
        actual_capture=None
        for method in methods:
            attempt={'capture':None,'output':None,'measurements':[]}
            try:
                if method=='grab':
                    img=ImageGrab.grab(bbox=(root.winfo_rootx(),root.winfo_rooty(),root.winfo_rootx()+root.winfo_width(),root.winfo_rooty()+root.winfo_height()),all_screens=False)
                    cap={'method':method,'success':True,'raw_rect':list(img.size),'note':'explicit bbox of own client rectangle; comparison only if this desktop permits content'}
                else:img,cap=copy_owned_client(hwnd,method,Image)
                attempt['capture']=cap
                if img is None or not cap.get('returned') or cap.get('error'):
                    attempt['capture_status']='NO_FRAME';continue
                rgb=img.convert('RGB');ex=rgb.getextrema();cap['rgb_extrema']=ex;cap['channel_mean']=[round(float(x),4) for x in ImageStat.Stat(rgb).mean]
                cap['uniform']=all(lo==hi for lo,hi in ex);cap['distinct_rgb_values']=len(rgb.getcolors(maxcolors=rgb.width*rgb.height) or [])
                if cap['uniform']:
                    attempt['capture_status']='CAPTURE_UNIFORM_'+('%02x%02x%02x'%tuple(x[0] for x in ex));continue
                image_path=args.output/f'ui-{method}.png';rgb.save(image_path,format='PNG');pngsha=sha(image_path)
                attempt['output']={'file':image_path.name,'sha256':pngsha,'width':rgb.width,'height':rgb.height}
                attempt['timing_samples_note']='same captured file, sequential warmups, per-repeat invocation time. OCR text checked as raw stdout.'
                base_invocation=lambda p:[str(native),str(p),'stdout','-l','eng','--oem','3','--psm','3']
                before=sha(image_path)
                if before!=pngsha:raise RuntimeError('capture bytes changed before OCR')
                def invoke(path,expected_sha):
                    if sha(path)!=expected_sha:raise RuntimeError('capture bytes changed prior to call')
                    start=time.perf_counter_ns()
                    with subprocess.Popen(base_invocation(path),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc:
                        stdout,stderr=proc.communicate(timeout=60)
                    elapsed=(time.perf_counter_ns()-start)/1e6
                    if proc.returncode:raise RuntimeError(f'Tesseract exit {proc.returncode}: '+stderr.decode('utf-8','replace')[:160])
                    if sha(path)!=expected_sha:raise RuntimeError('capture bytes changed during OCR')
                    return stdout,stderr.decode('utf-8','replace'),elapsed
                # Confirm captured bytes are same in memory as what native receives; comparison only, no visual result substituted.
                for _ in range(args.warmups):invoke(image_path,pngsha)
                for sample in range(args.repeats):
                    stdout,stderr,ms=invoke(image_path,pngsha);text=stdout.decode('utf-8','replace')
                    measured={'repeat':sample+1,'ms':ms,'raw_stdout_utf8_hex':stdout.hex(),'metrics':{'label':observe(LABEL,text),'button':observe(BUTTON,text),'all_visible_text':observe(refs['all_visible_text_reference'],text)}}
                    attempt['measurements'].append(measured);attempt['stderr_sample']=stderr
                    (args.output/f'ui-{method}-{sample+1}.txt').write_bytes(stdout)
                times=[x['ms'] for x in attempt['measurements']]
                attempt['capture_status']='MEASURED';attempt['summary']={'n':len(times),'min_ms':min(times),'median_ms':statistics.median(times),'max_ms':max(times),'unique_raw_outputs':sorted(set((args.output/f'ui-{method}-{i+1}.txt').read_text(encoding='utf-8') for i in range(len(times))))}
            except Exception as exc:
                attempt['capture_status']='CAPTURE_OR_OCR_ERROR';attempt['detail']=type(exc).__name__+': '+str(exc);attempt['traceback']=traceback.format_exc()[-1600:]
            result['methods'][method]=attempt;write_result()
        measured=[v for v in result['methods'].values() if v.get('capture_status')=='MEASURED']
        result['status']='MEASURED_OWN_TK_CAPTURE' if measured else 'OCR_UNAVAILABLE_CAPTURE_OR_CLI'
        write_result();return 0 if measured else 20
    finally:
        try:root.destroy()
        except t.TclError:pass


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine',type=Path,required=True);parser.add_argument('--include-temp',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--methods',nargs='+',default=['printwindow','bitblt']);parser.add_argument('--print-only',action='store_true');parser.add_argument('--grab-only',action='store_true')
    parser.add_argument('--repeats',type=int,default=5);parser.add_argument('--warmups',type=int,default=1)
    return run(parser.parse_args(argv))


if __name__=='__main__':raise SystemExit(main())
