# T-659 probe: measure checkbutton geometry + indicator box + caption offset in the 560x220 fixture.
import sys, time, os, json
sys.path.insert(0, r"C:\111\herness"); sys.path.insert(0, r"C:\111\herness\tools")
import tkinter as tk
from tools import av_occlusion as oc
from tools import av_shell_task as st
from PIL import Image
import numpy as np

root = tk.Tk(); root.title("AV shell task occl"); root.geometry("560x220+80+80"); root.resizable(False,False); root.configure(bg=st.BG)
lbl = tk.Label(root, text=st.T1, bg=st.BG, fg=st.FG, font=("Segoe UI", 11)); lbl.place(x=20, y=20)
var = tk.BooleanVar(value=False)
cb = tk.Checkbutton(root, text=st.CHECK, variable=var, bg=st.BG, fg=st.FG, activebackground=st.BG,
                    selectcolor="#ffffff", font=("Segoe UI", 11))
cb.place(x=20, y=100)
root.update_idletasks(); root.deiconify()
for _ in range(6): root.update(); time.sleep(0.03)
hwnd = int(root.winfo_id()); w,h = root.winfo_width(), root.winfo_height()
print("window", w, h, "check req", cb.winfo_reqwidth() if hasattr(cb,'winfo_reqwidth') else '?')
# widget screen rect via winfo of the checkbutton itself
print("cb winfo", cb.winfo_rootx(), cb.winfo_rooty(), cb.winfo_width(), cb.winfo_height())
# capture OFF then ON via PrintWindow client
rgb0, ms = oc.printwindow_client_rgb(hwnd, w, h)
var.set(True); root.update(); time.sleep(0.15); root.update()
rgb1, _ = oc.printwindow_client_rgb(hwnd, w, h)
a0 = np.frombuffer(rgb0, dtype=np.uint8).reshape(h, w, 3).astype(np.int16)
a1 = np.frombuffer(rgb1, dtype=np.uint8).reshape(h, w, 3).astype(np.int16)
diff = np.abs(a1 - a0).sum(axis=2) > 60
ys, xs = np.where(diff)
print("diff bbox x", xs.min(), xs.max(), "y", ys.min(), ys.max(), "count", len(xs))
# ink counts in candidate indicator boxes (window coords, y 100..124, x 20..44)
def ink(rgb, x0,y0,x1,y1):
    a = np.frombuffer(rgb, dtype=np.uint8).reshape(h,w,3)
    reg = a[y0:y1, x0:x1].astype(np.int16)
    lum = reg.mean(axis=2)
    return int((lum<128).sum()), lum.shape
for box in [(27,111,36,121),(26,110,38,122),(28,112,35,120),(24,104,40,120),(25,108,42,124)]:
    x0,y0,x1,y1=box
    print("box",box,"size",(x1-x0)*(y1-y0),"OFF",ink(rgb0,x0,y0,x1,y1)[0],"ON",ink(rgb1,x0,y0,x1,y1)[0])
# save crops for caption offset check
Image.frombytes("RGB",(w,h),rgb0).save(r"C:\111\herness\lab\tasks\T-659-evidence\probe_off.png") if os.path.isdir(r"C:\111\herness\lab\tasks\T-659-evidence") else None
root.destroy()
