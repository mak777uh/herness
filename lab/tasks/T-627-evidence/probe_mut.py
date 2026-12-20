import sys, time, json
sys.path.insert(0, r"C:\111\herness")
import tkinter as tk
from tools import av_shell_capture as cap
import numpy as np, dxcam
r = tk.Tk(); r.title("x"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4"); r.resizable(False, False)
lb = tk.Label(r, text="Export saved. Invoice 2026.", bg="#f4f4f4", fg="#101010", font=("Segoe UI", 11)); lb.place(x=20, y=20)
tk.Label(r, text="Save", bg="#e1e1e1", fg="#101010", font=("Segoe UI", 11)).place(x=20, y=70)
r.update_idletasks(); r.deiconify(); r.update(); r.lift(); time.sleep(0.3); r.update()
x, y = r.winfo_rootx(), r.winfo_rooty(); w, h = r.winfo_width(), r.winfo_height()
cam = dxcam.create(output_idx=0, processor_backend="numpy")
def grab():
    f = cam.grab(region=(x, y, x+w, y+h)); return np.ascontiguousarray(np.asarray(f)[:, :, :3]).astype("uint8", copy=False).tobytes()
a = grab()
lb.configure(text="Export saved. Invoice 2027."); r.update(); time.sleep(0.2); r.update()
b = grab()
print("len", len(a), len(b), "equal", a == b)
try:
    ch = cap.tile_diff(a, b, w, h, 16)
    print("tile_diff ->", type(ch), repr(ch)[:200])
    print("coalesce ->", repr(cap.coalesce_tiles(ch, w, h, gap=1))[:200])
except Exception as e:
    import traceback; traceback.print_exc()
r.destroy()
