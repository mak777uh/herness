#!/usr/bin/env python
"""Hidden-desktop worker — MUST run on the hidden desktop (launched via lpDesktop).

Does everything a desktop-bound agent needs, all invisible to the user:
  1. launch notepad.exe (inherits this desktop)
  2. find its window via EnumWindows (desktop-scoped — sees only hidden desktop)
  3. WM_SETTEXT into the edit control + WM_GETTEXT read-back (input proof)
  4. PrintWindow(PW_RENDERFULLCONTENT) screenshot -> PNG (capture proof)
  5. launch uia_dump.ps1 via powershell (inherits desktop) -> UIA tree proof
  6. emit JSON timings to stdout
"""
import ctypes
import ctypes.wintypes as wt
import json
import subprocess
import sys
import time
from pathlib import Path

u32 = ctypes.windll.user32
g32 = ctypes.windll.gdi32
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("hd_result.json")
SHOT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("hd_notepad.png")
T0 = time.perf_counter()
log = []
def mark(name, **kw):
    log.append({"step": name, "ms": round((time.perf_counter()-T0)*1000,1), **kw})

# 1) launch notepad
p = subprocess.Popen(["notepad.exe"])
mark("launch_notepad", pid=p.pid)
time.sleep(2.0)

# 2) find window on THIS desktop
found = []
WNDENUM = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
def cb(hwnd, _):
    if not u32.IsWindowVisible(hwnd):
        return True
    n = u32.GetWindowTextLengthW(hwnd)
    if n == 0:
        return True
    buf = ctypes.create_unicode_buffer(n+1)
    u32.GetWindowTextW(hwnd, buf, n+1)
    found.append((int(hwnd), buf.value))
    return True
u32.EnumWindows(WNDENUM(cb), 0)
mark("enum_windows", windows=found[:10])

hwnd = None
for h, t in found:
    if "notepad" in t.lower() or "блокнот" in t.lower() or " untitled" in t.lower():
        hwnd = h
        title = t
        break
if hwnd is None and found:
    hwnd, title = found[0]
mark("target", hwnd=hwnd, title=title)

# 3) input: WM_SETTEXT to edit child + WM_GETTEXT back
EDIT = 0x0001
WM_SETTEXT = 0x000C
WM_GETTEXT = 0x000D
child = u32.FindWindowExW(hwnd, None, "Edit", None)
if not child:
    # Win11 notepad may use RichEdit or different class; try first child window
    WNDENUM2 = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    kids = []
    def cb2(h, _):
        cls = ctypes.create_unicode_buffer(64)
        u32.GetClassNameW(h, cls, 64)
        kids.append((int(h), cls.value))
        return True
    u32.EnumChildWindows(hwnd, WNDENUM2(cb2), 0)
    mark("children", kids=kids[:10])
    edit = next((h for h, c in kids if c in ("Edit","RichEditD2DPT","RichEdit50W","NotepadTextBox")), None)
    if edit:
        child = edit
mark("edit_hwnd", edit=int(child) if child else 0)

text_in = "Hello from the hidden desktop — agent writes here"
if child:
    u32.SendMessageW(child, WM_SETTEXT, 0, text_in)
    buf = ctypes.create_unicode_buffer(512)
    u32.SendMessageW(child, WM_GETTEXT, 512, buf)
    mark("wm_roundtrip", sent=text_in[:30], got=buf.value[:60], match=buf.value==text_in)

# 4) PrintWindow screenshot
r = wt.RECT()
u32.GetWindowRect(hwnd, ctypes.byref(r))
w, h = r.right-r.left, r.bottom-r.top
mark("winrect", rect=[r.left,r.top,w,h])
hdc = u32.GetDC(0)
mem = g32.CreateCompatibleDC(hdc)
bmp = g32.CreateCompatibleBitmap(hdc, w, h)
g32.SelectObject(mem, bmp)
class PINFO(ctypes.Structure):
    _fields_=[("cbSize",wt.DWORD),("PageKey",ctypes.c_void_p)]
PW_RENDERFULLCONTENT = 0x00000002
ok = u32.PrintWindow(hwnd, mem, PW_RENDERFULLCONTENT)
mark("printwindow", ok=bool(ok))
# save bmp via PIL? use ctypes bits -> simpler: save via PIL ImageGrab? Use GDI->DIB is long;
# instead capture with PIL from screen? hidden desktop not on screen.
# Use PrintWindow into memory DC then GetDIBits minimal path:
import struct
class BITMAPINFOHEADER(ctypes.Structure):
    _fields_=[("biSize",wt.DWORD),("biWidth",ctypes.c_long),("biHeight",ctypes.c_long),
              ("biPlanes",wt.WORD),("biBitCount",wt.WORD),("biCompression",wt.DWORD),
              ("biSizeImage",wt.DWORD),("biXPelsPerMeter",ctypes.c_long),("biYPelsPerMeter",ctypes.c_long),
              ("biClrUsed",wt.DWORD),("biClrImportant",wt.DWORD)]
bih=BITMAPINFOHEADER(); bih.biSize=ctypes.sizeof(BITMAPINFOHEADER); bih.biWidth=w
bih.biHeight=-h; bih.biPlanes=1; bih.biBitCount=32; bih.biCompression=0
buf=(ctypes.c_ubyte*(w*h*4))()
g32.GetDIBits(mem,bmp,0,h,buf,ctypes.byref(bih),0)
# BGRA -> PNG via PIL
try:
    from PIL import Image
    import numpy as np
    arr=np.frombuffer(buf,dtype=np.uint8).reshape(h,w,4)[:,:,[2,1,0]]
    Image.fromarray(arr).save(SHOT)
    mark("screenshot", path=str(SHOT), nonblank=int((arr.mean(axis=(0,1))>30).sum()))
except Exception as e:
    mark("screenshot_fail", err=str(e))
g32.DeleteObject(bmp); g32.DeleteDC(mem); u32.ReleaseDC(0,hdc)

# 5) UIA dump via powershell (inherits this desktop)
ps = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
dump = Path(__file__).with_name("uia_dump.ps1")
try:
    q = subprocess.run([ps,"-NoProfile","-ExecutionPolicy","Bypass","-File",str(dump),
                        "-Title","локнот"],capture_output=True,encoding="utf8",
                       errors="replace",timeout=30)
    mark("uia_dump", rc=q.returncode, out_head=q.stdout[:200])
except Exception as e:
    mark("uia_dump_fail", err=str(e))

OUT.write_text(json.dumps({"log":log,"windows":found},ensure_ascii=False,indent=1),encoding="utf-8")
print(json.dumps({"done":True,"steps":len(log),"out":str(OUT)}))
