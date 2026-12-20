import sys, time
sys.path.insert(0, r"C:\111\herness")
import tkinter as tk
import numpy as np, dxcam
def test(mode):
    r = tk.Tk(); r.title("AV shell pilot"); r.geometry("520x160+100+100"); r.resizable(False, False); r.configure(bg="#f4f4f4")
    lbl = tk.Label(r, text="Export saved. Invoice 2026.", bg="#f4f4f4", fg="#101010", font=("Segoe UI", 11)); lbl.place(x=20, y=20)
    r.update_idletasks(); r.deiconify()
    for _ in range(4): r.update_idletasks(); r.update(); time.sleep(0.03)
    time.sleep(0.3); r.update()
    x, y = r.winfo_rootx(), r.winfo_rooty(); w, h = r.winfo_width(), r.winfo_height()
    cam = dxcam.create(output_idx=0, processor_backend="numpy")
    def grab(nfo=True):
        f = cam.grab(region=(x, y, x+w, y+h), new_frame_only=nfo)
        return None if f is None else np.asarray(f)[:, :, :3].copy()
    a = grab(True)
    lbl.configure(text="Export saved. Invoice 2027.")
    if mode == "sleep_update":
        time.sleep(0.2); r.update(); time.sleep(0.2); r.update()
    elif mode == "update_idletasks_sleep_update":
        r.update_idletasks(); time.sleep(0.2); r.update(); time.sleep(0.1); r.update()
    elif mode == "topmost":
        r.update(); r.wm_attributes("-topmost", 1); r.update(); time.sleep(0.1); r.wm_attributes("-topmost", 0); r.update()
    elif mode == "destroy_label_recreate":
        r.update(); lbl.destroy(); lbl = tk.Label(r, text="Export saved. Invoice 2027.", bg="#f4f4f4", fg="#101010", font=("Segoe UI", 11)); lbl.place(x=20, y=20); r.update()
    time.sleep(0.25)
    b = grab(True)
    print(mode, "new_frame_only True after:", None if b is None else (round(float(b.mean()),2), int(np.abs(a.astype(int)-b.astype(int)).sum())))
    r.destroy()
for m in ("sleep_update", "update_idletasks_sleep_update", "topmost", "destroy_label_recreate"):
    try: test(m)
    except Exception as e: print(m, "err", type(e).__name__, e)
