import tkinter as tk, time, sys, ctypes as C
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
btn.bind("<Enter>", lambda e: print("ENTER", flush=True)); r.bind_all("<ButtonPress-1>", lambda e: print("ALL press", e.widget, flush=True))
def go():
    r.wm_attributes("-topmost",1); r.update(); time.sleep(0.2); r.update()
    bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
    print("fg==top?", u.GetForegroundWindow()==int(r.wm_frame(),16), "fg", u.GetForegroundWindow(), "top", r.wm_frame(), "IsWindowEnabled", u.IsWindowEnabled(C.c_void_p(int(r.wm_frame(),16))), flush=True)
    u.SetCursorPos(bx,by); time.sleep(0.1); r.update()
    print("WindowFromPoint", u.WindowFromPoint(C.c_long(bx), C.c_long(by)) if False else "n/a")
    d=a.dispatch_click(bx,by); print("dispatch", d["ms"], flush=True)
    r.after(500, fin)
def fin():
    print("hits", hits["n"], flush=True); r.destroy()
r.after(400, go); r.mainloop()
