import sys, time
sys.path.insert(0, r"C:\111\herness")
import tkinter as tk
import numpy as np, dxcam
r = tk.Tk(); r.title("AV shell pilot"); r.geometry("520x160+100+100"); r.resizable(False, False); r.configure(bg="#f4f4f4")
lbl = tk.Label(r, text="Export saved. Invoice 2026.", bg="#f4f4f4", fg="#101010", font=("Segoe UI", 11)); lbl.place(x=20, y=20)
r.update_idletasks(); r.deiconify()
for _ in range(8): r.update_idletasks(); r.update(); time.sleep(0.05)
time.sleep(0.3); r.update()
x, y = r.winfo_rootx(), r.winfo_rooty(); w, h = r.winfo_width(), r.winfo_height()
cam = dxcam.create(output_idx=0, processor_backend="numpy")
def grab():
    return np.asarray(cam.grab(region=(x, y, x+w, y+h)))[:, :, :3].copy()
a = grab(); time.sleep(0.2); a2 = grab()
print("baseline stable", np.array_equal(a, a2), float(a.mean()))
lbl.configure(text="Export saved. Invoice 2027."); r.update(); time.sleep(0.3); r.update()
b = grab(); time.sleep(0.2); b2 = grab()
print("after mut:", float(b.mean()), "equal to a", np.array_equal(a, b), "sum diff", int(np.abs(a.astype(int)-b.astype(int)).sum()))
# try recreate camera
try:
    dxcam.create(output_idx=0, processor_backend="numpy")
except Exception as e: print("recreate err", e)
c = cam.grab(region=(x, y, x+w, y+h)); c = None if c is None else np.asarray(c)[:, :, :3]
print("after recreate same as b", c is not None and np.array_equal(c, b))
from PIL import Image
Image.fromarray(b).save(r"C:\111\herness\lab\tasks\T-627-evidence\probe_frame_mut2.png")
r.destroy()
