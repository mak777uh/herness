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
x, y = r.winfo_rootx(), r.winfo_rooty(); w, h = r.winfo_width(), r.winfo_height()
cam = dxcam.create(output_idx=0, processor_backend="numpy")
frames = []
for k in range(4):
    if k == 2:
        lbl.configure(text="Export saved. Invoice 2027."); r.update(); print("mutated at", k, lbl.cget("text"))
    r.update_idletasks(); r.update()
    f = cam.grab(region=(x, y, x+w, y+h)); frames.append(np.asarray(f)[:, :, :3].copy()); time.sleep(0.2)
for i in range(4):
    d = np.abs(frames[i].astype(int) - frames[0].astype(int)).sum(); print(i, int(d), "mean", float(frames[i].mean()), "dark(<200)", int((frames[i].min(axis=2) < 200).sum()))
print("frame0 vs 3 equal?", np.array_equal(frames[0], frames[3]))
Image.fromarray(frames[3]).save(r"C:\111\herness\lab\tasks\T-627-evidence\probe_frame_mut.png")
r.destroy()
