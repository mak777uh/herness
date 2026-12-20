import ctypes as C, tkinter as tk, time, os
u=C.windll.user32
u.GetForegroundWindow.restype=C.c_void_p; u.GetFocus.restype=C.c_void_p; u.GetParent.argtypes=[C.c_void_p]; u.GetParent.restype=C.c_void_p
u.SetForegroundWindow.argtypes=[C.c_void_p]
sys_path=r"C:\111\herness"
import sys; sys.path.insert(0, sys_path)
from tools import av_shell_action as a
hits={"n":0}
r=tk.Tk(); r.title("AV action probe"); r.geometry("520x160+100+100"); r.resizable(False,False); r.configure(bg="#f4f4f4")
lbl=tk.Label(r,text="Export saved. Invoice 2026.",bg="#f4f4f4",fg="#101010",font=("Segoe UI",11)); lbl.place(x=20,y=20)
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), lbl.configure(text="Export saved. Invoice 2027."))); btn.place(x=20,y=56,width=64,height=30)
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.3); r.update()
print("fg before", u.GetForegroundWindow(), "top", u.GetParent(C.c_void_p(r.winfo_id())))
bx, by = btn.winfo_rootx()+32, btn.winfo_rooty()+15
print("click at", bx, by)
d=a.dispatch_click(bx, by); print("dispatch", {k:d[k] for k in ('ms','cursor','sent_down','sent_up')})
for i in range(6): r.update(); time.sleep(0.05)
print("after 1st click: hits", hits["n"], "text", lbl.cget("text"), "fg", u.GetForegroundWindow())
if hits["n"] == 0:
    d=a.dispatch_click(bx, by); print("second click dispatch", d["ms"])
    for i in range(8): r.update(); time.sleep(0.05)
    print("after 2nd click: hits", hits["n"], "text", lbl.cget("text"))
r.destroy()
