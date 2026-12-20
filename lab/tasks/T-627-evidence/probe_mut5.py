import sys, time
sys.path.insert(0, r"C:\111\herness")
import tkinter as tk
import numpy as np, dxcam
r = tk.Tk(); r.title("AV shell pilot"); r.geometry("520x160+100+100"); r.resizable(False, False); r.configure(bg="#f4f4f4")
lbl = tk.Label(r, text="Export saved. Invoice 2026.", bg="#f4f4f4", fg="#101010", font=("Segoe UI", 11)); lbl.place(x=20, y=20)
r.update_idletasks(); r.deiconify()
for _ in range(4): r.update_idletasks(); r.update(); time.sleep(0.03)
time.sleep(0.2); r.update()
x, y = r.winfo_rootx(), r.winfo_rooty(); w, h = r.winfo_width(), r.winfo_height()
cam = dxcam.create(output_idx=0, processor_backend="numpy")
def grab():
    return np.asarray(cam.grab(region=(x, y, x+w, y+h)))[:, :, :3].copy()
a = grab()
print("hwnd", hex(r.winfo_id()), "style", hex(int(r.tk.call("wm","attributes",".", "-toolwindow", 1) or 0)) if False else "")
lbl.configure(text="Export saved. Invoice 2027.")
r.update_idletasks(); r.update()
for i in range(12):
    time.sleep(0.25)
    b = grab(); d = int(np.abs(a.astype(int)-b.astype(int)).sum())
    print(i, "diff", d, "mean", round(float(b.mean()),3), "dark", int((b.min(axis=2)<200).sum()))
    if d: break
r.destroy()
