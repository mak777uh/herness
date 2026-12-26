#!/usr/bin/env python3
"""T-577: one explicitly isolated Tk read→act→verify fixture; typed UIA unavailability.

Only a temporary Tk window owned by this process is used. No generic OS input, network,
owner documents, passive-desktop collection or screenshot of personal data. If real UIA
collection is unavailable, the run records a typed result and stops before any act.
"""
from __future__ import annotations
import argparse, ctypes, datetime, json, os, sys, tempfile, time, uuid
from pathlib import Path
if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.agent_view_win import capture_uia, UiaUnavailable, WinAgentViewError


def window_text(hwnd, *, read_native=ctypes.windll.user32.GetWindowTextW,
                text_length=ctypes.windll.user32.GetWindowTextLengthW):
    """Read the visible caption of our temp fixture window (COM-free, no action)."""
    n = int(text_length(hwnd))
    if n <= 0:
        raise ValueError('WINDOW_TEXT_UNAVAILABLE')
    buf = ctypes.create_unicode_buffer(n + 1)
    if not read_native(hwnd, buf, n + 1):
        raise ValueError('WINDOW_TEXT_UNREADABLE')
    return buf.value


def run(out: Path, *, timeout_ms: int=7000) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    started=time.monotonic()
    record={'task':'T-577','scenario':'own temp Tk label/button/status read→act→verify',
            'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'fixture_id':'av-e2e-temp-'+uuid.uuid4().hex[:12], 'snapshots':[], 'actions':[], 'artifacts':[]}
    record_path=out/'transcript.json'
    def flush(status, code=None, reason=None):
        record.update({'status':status,'result_code':code,'reason':reason,'duration_ms':round((time.monotonic()-started)*1000,3)})
        record_path.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        return record
    if os.environ.get('HERNESS_E2E_BEFORE_UIA_ONLY') == '1':
        return flush('UNAVAILABLE','BEFORE_UIA','forced unavailable control, no fixture was created')
    os.environ['WEBVIEW2_USER_DATA_FOLDER']=str(out/'no-browser-profile')
    import tkinter as tk
    with tempfile.TemporaryDirectory(prefix='av-e2e-temp-') as root:
        os.environ['TEMP']=root; os.environ['TMP']=root
        rootm=tk.Tk()  # geometry-only fixture; no external data or account context.
        try:
            rootm.title(record['fixture_id']); rootm.geometry('440x180+90+90'); rootm.resizable(False,False)
            result=tk.StringVar(value='NOT_VERIFIED'); latched=tk.StringVar(value='')
            button_label='Отправить фиксированный ответ'
            header_label='Только тестовые данные'
            tk.Label(rootm,text=header_label).pack()
            # Only the button has a native Invoke action. No synthetic keyboard/pointer event.
            tk.Button(rootm,text=button_label,command=lambda: latched.set('TEST-OK-577')).pack()
            # Updating a Tk variable updates displayed state; NOT persisted to a file.
            tk.Label(rootm,textvariable=latched).pack()
            tk.Label(rootm,textvariable=result).pack()
            rootm.update_idletasks(); rootm.update()
            hwnd=int(rootm.winfo_id())
            # Tk child wrapper: winfo_id is the window frame's client HWND via WM on Windows.
            try: hwnd=ctypes.windll.user32.GetParent(hwnd) or hwnd  # Tk toplevel wrapper on Windows
            except (AttributeError, OSError): pass
            caption_before=window_text(hwnd)
            record['fixture']={'title':caption_before,'class':'TkTopLevel','hwnd':hwnd,'controls':[header_label,button_label,latched.get(),result.get()]}
            if caption_before != record['fixture_id']:
                return flush('UNAVAILABLE','FIXTURE_WINDOW_MISMATCH','only our temp fixture may be read')
            try:
                raw=capture_uia(hwnd=hwnd,timeout_ms=timeout_ms)
            except UiaUnavailable as err:
                record['uia_error']=err.to_dict()
                return flush('UNAVAILABLE','UIA_UNAVAILABLE','real capture unavailable; stop before act; no GUI input substitute')
            except WinAgentViewError as err:
                record['uia_error']=err.to_dict()
                if err.code == "CAPTURE_NOT_IMPLEMENTED":
                    return flush(
                        'CAPTURED_NOT_IMPLEMENTED',
                        'VERIFY_CONTRACT_PENDING',
                        'UIA COM activated, but CacheRequest/FindAll traversal is not implemented; stop before act',
                    )
                return flush('UNAVAILABLE',err.code,'typed UIA adapter failure before act')
            record['snapshots'].append({'when':'before','raw':raw})
            after=capture_uia(hwnd=hwnd,timeout_ms=timeout_ms)
            record['snapshots'].append({'when':'after_read','raw':after})
            return flush('CAPTURED_NOT_IMPLEMENTED','VERIFY_CONTRACT_PENDING','adapter returned capture; inspect before/after raw shape and do not invent action or UI evidence')
        finally:
            try: rootm.destroy()
            except tk.TclError: pass


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--out',type=Path,required=True); ap.add_argument('--timeout-ms',type=int,default=7000)
    args=ap.parse_args(); r=run(args.out,timeout_ms=args.timeout_ms)
    print(json.dumps({k:r.get(k) for k in ('status','result_code','reason','duration_ms','uia_error')},ensure_ascii=False))
    raise SystemExit(0 if r['status']=='VERIFIED' else 2)
