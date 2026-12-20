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
cam = dxcam.create(output_idx=0, processor_backend="numpy")
fr = []
for k in range(9):
    if k == 7:
        lbl.configure(text="Export saved. Invoice 2027."); r.update_idletasks(); r.update(); time.sleep(0.05)
        r.wm_attributes("-topmost", 1); r.update(); time.sleep(0.05); r.wm_attributes("-topmost", 0); r.update(); time.sleep(0.1); r.update()
    r.update_idletasks(); r.update()
    f = cam.grab(region=(x, y, x+w, y+h)); fr.append(np.asarray(f)[:, :, :3].copy()); time.sleep(0.15)
prev = fr[6]; cur = fr[7]
d = np.any(prev != cur, axis=2); ys, xs = np.nonzero(d)
print("changed px", len(xs), "bbox", xs.min(), xs.max(), ys.min(), ys.max(), "rows", sorted(set(ys.tolist()))[:10], "...", "cols", sorted(set(xs.tolist()))[:10])
print("frame 6 mean", prev.mean(), "frame 7 mean", cur.mean())
r.destroy()
