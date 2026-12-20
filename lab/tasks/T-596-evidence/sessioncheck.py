import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import tkinter as t
from PIL import Image, ImageGrab, ImageStat
import os, sys, time
k=c.windll.kernel32;u=c.windll.user32;g=c.windll.gdi32
k.GetCurrentProcessId.restype=w.DWORD
sid=w.DWORD();k.ProcessIdToSessionId(k.GetCurrentProcessId(),c.byref(sid))
print('session',sid.value,'active',k.WTSGetActiveConsoleSessionId() if hasattr(k,'WTSGetActiveConsoleSessionId') else '?');sys.stdout.flush()
a=t.Tk();a.withdraw();a.overrideredirect(True);a.geometry('640x190+32+32');a.configure(bg='#edf2f7');a.report_callback_exception=lambda *x: print('callback error');a.update_idletasks();a.deiconify();a.update()
print('own hwnd',a.wm_frame(),a.winfo_id(),'geom',a.winfo_rootx(),a.winfo_rooty(),a.winfo_width(),a.winfo_height());sys.stdout.flush()
u.GetDpiForWindow.argtypes=[w.HWND];u.GetDpiForWindow.restype=w.UINT
print('dpi',u.GetDpiForWindow(a.winfo_id()))
if '--grab' in sys.argv:
    try:
        im=ImageGrab.grab(bbox=(a.winfo_rootx(),a.winfo_rooty(),a.winfo_rootx()+a.winfo_width(),a.winfo_rooty()+a.winfo_height()));print('grab',im.size,im.getextrema(),ImageStat.Stat(im).mean)
    except Exception as e:print(type(e).__name__,str(e))
a.destroy()
