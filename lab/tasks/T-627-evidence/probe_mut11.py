import sys, time
sys.path.insert(0, r"C:\111\herness")
import numpy as np
from PIL import Image
# compare the two probe frames saved (a and b) if a exists? Not saved a. Redo quick: grab a, mutate, grab b, print diff by regions
import tkinter as tk, dxcam
r = tk.Tk(); r.title("AV shell pilot"); r.geometry("520x160+100+100"); r.resizable(False, False); r.configure(bg="#f4f4f4")
lbl = tk.Label(r, text="Export saved. Invoice 2026.", bg="#f4f4f4", fg="#101010", font=("Segoe UI", 11)); lbl.place(x=20, y=20)
tk.Label(r, text="Save", bg="#e1e1e1", fg="#101010", font=("Segoe UI", 11)).place(x=20, y=70)
r.update_idletasks(); r.deiconify()
for _ in range(5): r.update_idletasks(); r.update(); time.sleep(0.03)
x, y, w, h = r.winfo_rootx(), r.winfo_rooty(), r.winfo_width(), r.winfo_height()
cam = dxcam.create(output_idx=0, processor_backend="numpy")
def grab(): return np.asarray(cam.grab(region=(x,y,x+w,y+h)))[:, :, :3].copy()
a = grab()
lbl.configure(text="Export saved. Invoice 2027."); r.update_idletasks(); r.update(); time.sleep(0.05)
a_after_update = grab()
r.wm_attributes("-topmost",1); r.update(); time.sleep(0.05); r.wm_attributes("-topmost",0); r.update(); time.sleep(0.1); r.update()
b = grab()
da = np.any(a != a_after_update, axis=2); db = np.any(a != b, axis=2)
for name, d in (("after plain update", da), ("after toggle", db)):
    ys, xs = np.nonzero(d)
    print(name, "changed px", len(xs), (xs.min(), xs.max(), ys.min(), ys.max()) if len(xs) else None)
    if len(xs):
        print("   rows histogram top", np.bincount(ys, minlength=160).nonzero()[0][:20], "cols top", np.bincount(xs, minlength=520).nonzero()[0][:30])
print("a mean", a.mean(), "b mean", b.mean())
r.destroy()
