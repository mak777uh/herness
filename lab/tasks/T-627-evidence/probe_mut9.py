import sys, time
sys.path.insert(0, r"C:\111\herness")
import tkinter as tk
import numpy as np, dxcam
from PIL import Image
r = tk.Tk(); r.title("AV shell pilot"); r.geometry("520x160+100+100"); r.resizable(False, False); r.configure(bg="#f4f4f4")
lbl = tk.Label(r, text="Export saved. Invoice 2026.", bg="#f4f4f4", fg="#101010", font=("Segoe UI", 11)); lbl.place(x=20, y=20)
tk.Label(r, text="Save", bg="#e1e1e1", fg="#101010", font=("Segoe UI", 11)).place(x=20, y=70)
r.update_idletasks(); r.deiconify()
for _ in range(4): r.update_idletasks(); r.update(); time.sleep(0.03)
time.sleep(0.3); r.update()
x, y = r.winfo_rootx(), r.winfo_rooty(); w, h = r.winfo_width(), r.winfo_height()
cam = dxcam.create(output_idx=0, processor_backend="numpy")
def grab(nfo=True):
    f = cam.grab(region=(x, y, x+w, y+h), new_frame_only=nfo)
    return None if f is None else np.asarray(f)[:, :, :3].copy()
frames = []
frames.append(grab(True)); time.sleep(0.15)
print("baseline mean", round(float(frames[0].mean()),2))
# mutation at frame 2: change text + force desktop repaint via topmost toggle (window stays same place/size; only z-order flag toggled)
lbl.configure(text="Export saved. Invoice 2027."); r.update_idletasks(); r.update(); time.sleep(0.05)
r.wm_attributes("-topmost", 1); r.update(); time.sleep(0.05); r.wm_attributes("-topmost", 0); r.update(); time.sleep(0.1); r.update()
for i in range(3):
    f = grab(True)
    if f is not None:
        frames.append(f); print("post", i, "mean", round(float(f.mean()),2), "diff sum vs base", int(np.abs(f.astype(int)-frames[0].astype(int)).sum()))
    else:
        print("post", i, "None")
    time.sleep(0.15)
from tools import av_shell_capture as cap
ch = cap.tile_diff(frames[0].tobytes(), frames[-1].tobytes(), w, h, 16)
cd = cap.coalesce_tiles(ch, w, h, gap=1)
print("tiles", len(ch), "coalesced", cd)
Image.fromarray(frames[-1]).save(r"C:\111\herness\lab\tasks\T-627-evidence\probe_frame_mut3.png")
r.destroy()
