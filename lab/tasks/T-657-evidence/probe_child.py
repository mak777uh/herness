# T-657 probe: identify the real client hwnd of a Tk toplevel and measure PrintWindow alignment.
import ctypes as C, sys, time, os
sys.path.insert(0, r"C:\111\herness")
sys.path.insert(0, r"C:\111\herness\tools")
import tkinter as tk
from tools import av_occlusion as oc
from tools import av_shell_action as A

u32, g32 = oc.u32, oc.g32
RECT4 = C.c_long * 4

def children(hwnd):
    out = []
    WNDENUM = C.WINFUNCTYPE(C.c_int, C.c_void_p, C.c_void_p)
    @WNDENUM
    def cb(h, lp):
        cls = C.create_unicode_buffer(64); u32.GetClassNameW(h, cls, 64)
        r = RECT4(); u32.GetWindowRect(h, C.byref(r))
        cr = RECT4(); u32.GetClientRect(h, C.byref(cr))
        out.append({"hwnd": int(h), "cls": cls.value,
                    "winrect": [int(r[0]), int(r[1]), int(r[2]-r[0]), int(r[3]-r[1])],
                    "client": [int(cr[0]), int(cr[1]), int(cr[2]-cr[0]), int(cr[3]-cr[1])]})
        return 1
    u32.EnumChildWindows(C.c_void_p(hwnd), cb, 0)
    return out

root = tk.Tk(); root.title("PROBE"); root.geometry("560x220+300+300")
tk.Label(root, text="Invoice export", bg="#f4f4f4").place(x=20, y=20)
root.update_idletasks(); root.deiconify()
for _ in range(6): root.update(); time.sleep(0.03)
hwnd = int(root.winfo_id()); top = int(u32.GetParent(C.c_void_p(hwnd)) or hwnd)
print("winfo_id", hwnd, "GetParent->", top, "rootx/y", root.winfo_rootx(), root.winfo_rooty(), "w/h", root.winfo_width(), root.winfo_height())
for hname, h in (("winfo_id", hwnd), ("parent", top)):
    print("== children of", hname, h)
    for c in children(h): print("  ", c)
# PW on each candidate, report where bright text rows are (simple row-mean profile)
from PIL import Image
import numpy as np
for name, h, w, hh in (("winfo_id", hwnd, 560, 220), ("parent", top, 560, 220)):
    try:
        rgb, ms = oc.printwindow_client_rgb(h, w, hh)
        a = np.frombuffer(rgb, dtype=np.uint8).reshape(hh, w, 3)
        # rows that are not near-bg (#f4f4f4) → content rows
        bg = np.array([244,244,244], dtype=np.int16)
        diff = np.abs(a.astype(np.int16) - bg).sum(axis=2)
        rows = np.where((diff > 60).sum(axis=1) > 5)[0]
        print(name, "pw_ms", round(ms,1), "content rows", (rows.min(), rows.max()) if len(rows) else None, "h", hh)
    except Exception as e:
        print(name, "PW fail", e)
root.destroy()
