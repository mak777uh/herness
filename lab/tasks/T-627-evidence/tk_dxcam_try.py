import sys, json, time, tkinter as tk
try:
    import dxcam, numpy as np
    root = tk.Tk(); root.title("AV pilot probe"); root.geometry("520x160+100+100"); root.configure(bg="#f4f4f4")
    lbl = tk.Label(root, text="Export saved. Invoice 2026.", bg="#f4f4f4", fg="#101010", font=("Segoe UI", 10)); lbl.place(x=20, y=20)
    btn = tk.Label(root, text="Save", bg="#e1e1e1", fg="#101010", font=("Segoe UI", 10)); btn.place(x=20, y=70)
    root.update(); time.sleep(0.3); root.update()
    cam = dxcam.create(output_idx=0, processor_backend="numpy")
    f = cam.grab(region=(100, 100, 620, 260))
    print("dxcam frame:", None if f is None else (f.shape, f.dtype, int(f.min()), int(f.max())))
    if f is not None:
        print("mean", float(f.mean()), "top-left", f[0,0].tolist(), "label area", f[25,30].tolist())
    root.destroy()
except Exception as e:
    import traceback; traceback.print_exc()
