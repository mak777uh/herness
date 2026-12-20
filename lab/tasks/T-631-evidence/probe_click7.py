import ctypes as C, tkinter as tk, time, sys
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
u=C.windll.user32
class POINT(C.Structure): _fields_=[("x", C.c_long), ("y", C.c_long)]
u.WindowFromPoint.argtypes=[POINT]; u.WindowFromPoint.restype=C.c_void_p
hits={"n":0}
r=tk.Tk(); r.title("AV action probe"); r.geometry("520x160+100+100"); r.resizable(False,False); r.configure(bg="#f4f4f4")
lbl=tk.Label(r,text="Export saved. Invoice 2026.",bg="#f4f4f4",fg="#101010",font=("Segoe UI",11)); lbl.place(x=20,y=20)
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), lbl.configure(text="Export saved. Invoice 2027."))); btn.place(x=20,y=56,width=64,height=30)
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
r.wm_attributes("-topmost", 1); r.update(); time.sleep(0.15); r.update()
bx, by = btn.winfo_rootx()+32, btn.winfo_rooty()+15
h=u.WindowFromPoint(POINT(bx, by)); print("WindowFromPoint while topmost:", h, "button hwnd", btn.winfo_id(), "same?", h in (btn.winfo_id(), int(r.wm_frame(),16)))
d=a.dispatch_click(bx, by); print("dispatch", {k:d[k] for k in ('ms','cursor','sent_down','sent_up')})
for i in range(10): r.update(); time.sleep(0.05)
print("after click (topmost=1): hits", hits["n"], "text", lbl.cget("text"))
r.destroy()
