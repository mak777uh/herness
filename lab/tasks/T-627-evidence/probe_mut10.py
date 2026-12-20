import sys, time
sys.path.insert(0, r"C:\111\herness")
import tkinter as tk
import numpy as np, dxcam
from PIL import Image
r = tk.Tk(); r.title("AV shell pilot"); r.geometry("520x160+100+100"); r.resizable(False, False); r.configure(bg="#f4f4f4")
lbl = tk.Label(r, text="Export saved. Invoice 2026.", bg="#f4f4f4", fg="#101010", font=("Segoe UI", 11)); lbl.place(x=20, y=20)
tk.Label(r, text="Save", bg="#e1e1e1", fg="#101010", font=("Segoe UI", 11)).place(x=20, y=70)
r.update_idletasks(); r.deiconify()
for _ in range(5): r.update_idletasks(); r.update(); time.sleep(0.03)
x, y, w, h = r.winfo_rootx(), r.winfo_rooty(), r.winfo_width(), r.winfo_height()
print("rect", x,y,w,h, "label bbox", lbl.winfo_x(), lbl.winfo_y(), lbl.winfo_width(), lbl.winfo_height())
cam = dxcam.create(output_idx=0, processor_backend="numpy")
def grab():
    return np.asarray(cam.grab(region=(x,y,x+w,y+h)))[:, :, :3].copy()
a = grab()
lbl.configure(text="Export saved. Invoice 2027."); r.update_idletasks(); r.update(); time.sleep(0.05)
r.wm_attributes("-topmost",1); r.update(); time.sleep(0.05); r.wm_attributes("-topmost",0); r.update(); time.sleep(0.1); r.update()
b = grab()
d = np.any(a != b, axis=2)
ys, xs = np.nonzero(d)
print("changed px", len(xs), "bbox x", xs.min(), xs.max(), "y", ys.min(), ys.max() if len(ys) else None)
Image.fromarray(b).save(r"C:\111\herness\lab\tasks\T-627-evidence\probe_changed_b.png")
Image.fromarray(np.where(d[...,None], np.array([255,0,0],dtype=np.uint8), (a//3+170).astype(np.uint8))).save(r"C:\111\herness\lab\tasks\T-627-evidence\probe_changed_mask.png")
r.destroy()
