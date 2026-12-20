import sys, time
sys.path.insert(0, r"C:\111\herness")
import tkinter as tk
import numpy as np, dxcam
r = tk.Tk(); r.title("AV shell pilot"); r.geometry("520x160+100+100"); r.resizable(False, False); r.configure(bg="#f4f4f4")
lbl = tk.Label(r, text="Export saved. Invoice 2026.", bg="#f4f4f4", fg="#101010", font=("Segoe UI", 11)); lbl.place(x=20, y=20)
r.update_idletasks(); r.deiconify()
for _ in range(4): r.update_idletasks(); r.update(); time.sleep(0.03)
time.sleep(0.3); r.update()
x, y = r.winfo_rootx(), r.winfo_rooty(); w, h = r.winfo_width(), r.winfo_height()
cam = dxcam.create(output_idx=0, processor_backend="numpy")
def grab(nfo):
    f = cam.grab(region=(x, y, x+w, y+h), new_frame_only=nfo)
    return None if f is None else np.asarray(f)[:, :, :3].copy()
a = grab(True); a0 = grab(False)
print("a mean", round(float(a.mean()),2), "a0", round(float(a0.mean()),2))
# mutation only
lbl.configure(text="Export saved. Invoice 2027."); r.update()
time.sleep(0.25)
b = grab(True); print("after plain update: new_frame_only True ->", None if b is None else round(float(b.mean()),2))
# force repaint by moving window by 1 px and back? geometry change triggers redraw + new frame
r.geometry("520x160+101+100"); r.update(); time.sleep(0.1); r.update()
c = grab(True); print("after geometry move: new_frame_only True ->", None if c is None else (round(float(c.mean()),2), int(np.abs(a.astype(int)-c.astype(int)).sum())))
r.geometry("520x160+100+100"); r.update(); time.sleep(0.1); r.update()
d = grab(True); print("move back ->", None if d is None else (round(float(d.mean()),2), int(np.abs(a.astype(int)-d.astype(int)).sum())))
r.destroy()
