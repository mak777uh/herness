import ctypes as C, tkinter as tk, time, sys
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
u=C.windll.user32
class POINT(C.Structure): _fields_=[("x", C.c_long), ("y", C.c_long)]
u.WindowFromPoint.argtypes=[POINT]; u.WindowFromPoint.restype=C.c_void_p
u.SetForegroundWindow.argtypes=[C.c_void_p]; u.ShowWindow.argtypes=[C.c_void_p, C.c_int]; u.BringWindowToTop.argtypes=[C.c_void_p]
u.GetForegroundWindow.restype=C.c_void_p
u.GetParent.argtypes=[C.c_void_p]; u.GetParent.restype=C.c_void_p
hits={"n":0}
r=tk.Tk(); r.title("AV action probe"); r.geometry("520x160+100+100"); r.resizable(False,False); r.configure(bg="#f4f4f4")
lbl=tk.Label(r,text="Export saved. Invoice 2026.",bg="#f4f4f4",fg="#101010",font=("Segoe UI",11)); lbl.place(x=20,y=20)
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), lbl.configure(text="Export saved. Invoice 2027."))); btn.place(x=20,y=56,width=64,height=30)
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
top=u.GetParent(C.c_void_p(r.winfo_id()))
r.wm_attributes("-topmost", 1); r.update(); time.sleep(0.1); r.wm_attributes("-topmost", 0); r.update(); time.sleep(0.1)
print("trying SetForegroundWindow", u.SetForegroundWindow(top)); r.update(); time.sleep(0.2); r.update()
print("fg now", u.GetForegroundWindow(), "top", top)
bx, by = btn.winfo_rootx()+32, btn.winfo_rooty()+15
print("WindowFromPoint at click:", u.WindowFromPoint(POINT(bx, by)), "button hwnd", btn.winfo_id())
d=a.dispatch_click(bx, by); print("dispatch", {k:d[k] for k in ('ms','cursor','sent_down','sent_up')})
for i in range(10): r.update(); time.sleep(0.05)
print("after click: hits", hits["n"], "text", lbl.cget("text"))
r.destroy()
