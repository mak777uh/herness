import time, sys, json
sys.path.insert(0, r"C:\111\herness")
import tkinter as tk
print("tk", tk.TkVersion)
r = tk.Tk(); r.title("x"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4"); r.resizable(False, False)
tk.Label(r, text="Export saved. Invoice 2026.", bg="#f4f4f4", font=("Segoe UI", 11)).place(x=20, y=20)
r.update_idletasks(); r.deiconify(); r.update(); r.lift()
print("rootx/y", r.winfo_rootx(), r.winfo_rooty(), "viewable", r.winfo_viewable(), "ismapped", r.winfo_ismapped(), "state", r.state(), r.wm_attributes('-topmost'))
time.sleep(0.4)
import dxcam, numpy as np
cam = dxcam.create(output_idx=0, processor_backend="numpy")
rootx, rooty = r.winfo_rootx(), r.winfo_rooty(); w, h = r.winfo_width(), r.winfo_height()
for i in range(3):
    f = cam.grab(region=(rootx, rooty, rootx+w, rooty+h))
    print("frame", i, None if f is None else (f.shape, int(f.min()), int(f.max()), float(f.mean())))
    if f is not None and i == 2:
        f2 = np.asarray(f)[:, :, :3]
        diff = (f2 < 240).sum()
        print("dark pixels", int(diff))
        from PIL import Image
        Image.fromarray(f2).save(r"C:\111\herness\lab\tasks\T-627-evidence\probe_frame.png")
    time.sleep(0.2)
r.destroy()
