# T-659 debug: dump full initial DXGI frame + caption-region crops, OCR each.
import sys, time, os
sys.path.insert(0, r"C:\111\herness"); sys.path.insert(0, r"C:\111\herness\tools")
import tkinter as tk
import numpy as np, dxcam
from tools import av_shell_task as st
from tools import av_click_state as cs
from PIL import Image

root = tk.Tk(); root.title("AV shell task occl"); root.geometry("560x220+80+80"); root.resizable(False,False); root.configure(bg=st.BG)
tk.Label(root, text=st.T1, bg=st.BG, fg=st.FG, font=("Segoe UI", 11)).place(x=20, y=20)
tk.Button(root, text=st.SAVE, bg="#e1e1e1", fg=st.FG, font=("Segoe UI", 11), relief="raised", bd=1).place(x=20, y=56, width=64, height=30)
tk.Button(root, text=st.CLEAR, bg="#e1e1e1", fg=st.FG, font=("Segoe UI", 11), relief="raised", bd=1).place(x=100, y=56, width=64, height=30)
var = tk.BooleanVar(value=False)
tk.Checkbutton(root, text=st.CHECK, variable=var, bg=st.BG, fg=st.FG, activebackground=st.BG, selectcolor="#ffffff", font=("Segoe UI", 11)).place(x=20, y=100)
root.update_idletasks(); root.deiconify()
for _ in range(8): root.update_idletasks(); root.update(); time.sleep(0.03)
time.sleep(0.2); root.update()
root.wm_attributes("-topmost",1); root.update(); time.sleep(0.05); root.wm_attributes("-topmost",0); root.update(); time.sleep(0.12); root.update()
x0,y0 = root.winfo_rootx(), root.winfo_rooty(); w,h = root.winfo_width(), root.winfo_height()
print("rect",x0,y0,w,h)
cam = dxcam.create(output_idx=0, processor_backend="numpy")
f=None
for _ in range(12):
    root.update(); f=cam.grab(region=(x0,y0,x0+w,y0+h), new_frame_only=True)
    if f is not None: break
    time.sleep(0.1)
rgb = np.ascontiguousarray(np.asarray(f)[:,:,:3].astype("uint8",copy=False)).tobytes()
out=r"C:\111\herness\lab\tasks\T-659-evidence"
Image.frombytes("RGB",(w,h),rgb).save(out+r"\dbg_dxgi_full.png")
cs._crop_rgb_png(rgb,w,cs.CAPTION_RECT,out+r"\dbg_caption.png")
cs._crop_rgb_png(rgb,w,[20,98,120,36],out+r"\dbg_checkwidget.png")
print("ink_dark",sum(1 for s in cs.ink_samples(rgb,w,cs.INDICATOR_BOX) if s<128),"state",cs.state_from_frame(rgb,w))
root.destroy()
