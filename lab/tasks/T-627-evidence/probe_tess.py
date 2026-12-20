import sys, time
sys.path.insert(0, r"C:\111\herness")
import tkinter as tk
import numpy as np, dxcam
from PIL import Image
import subprocess, os, tempfile
tess = os.path.join(os.environ["TEMP"], "dsh-t592-ocr", "portable", "tesseract.exe")
env = dict(os.environ, TESSDATA_PREFIX=os.path.join(os.path.dirname(tess), "tessdata"))
def render(text):
    r = tk.Tk(); r.title("AV shell pilot"); r.geometry("520x160+100+100"); r.resizable(False, False); r.configure(bg="#f4f4f4")
    lbl = tk.Label(r, text=text, bg="#f4f4f4", fg="#101010", font=("Segoe UI", 11)); lbl.place(x=20, y=20)
    tk.Label(r, text="Save", bg="#e1e1e1", fg="#101010", font=("Segoe UI", 11)).place(x=20, y=70)
    r.update_idletasks(); r.deiconify()
    for _ in range(5): r.update_idletasks(); r.update(); time.sleep(0.03)
    r.wm_attributes("-topmost",1); r.update(); time.sleep(0.05); r.wm_attributes("-topmost",0); r.update(); time.sleep(0.15); r.update()
    x, y, w, h = r.winfo_rootx(), r.winfo_rooty(), r.winfo_width(), r.winfo_height()
    cam = dxcam.create(output_idx=0, processor_backend="numpy")
    f = None
    for _ in range(5):
        f = cam.grab(region=(x, y, x+w, y+h)); 
        if f is not None: break
        time.sleep(0.1)
    r.destroy()
    return np.asarray(f)[:, :, :3].copy()
a = render("Export saved. Invoice 2026."); b = render("Export saved. Invoice 2027.")
print("frames mean", a.mean(), b.mean(), "diff px", int(np.any(a != b, axis=2).sum()))
Image.fromarray(a).save(r"C:\111\herness\lab\tasks\T-627-evidence\synth_a_2026.png"); Image.fromarray(b).save(r"C:\111\herness\lab\tasks\T-627-evidence\synth_b_2027.png")
for name, png in (("a", r"C:\111\herness\lab\tasks\T-627-evidence\synth_a_2026.png"), ("b", r"C:\111\herness\lab\tasks\T-627-evidence\synth_b_2027.png")):
    for psm in ("6", "7", "11", "3"):
        proc = subprocess.run([tess, png, "stdout", "-l", "eng", "--oem", "3", "--psm", psm], capture_output=True, env=env, timeout=60)
        print(name, "psm", psm, "->", repr(proc.stdout.decode("utf-8","replace").strip())[:100])
