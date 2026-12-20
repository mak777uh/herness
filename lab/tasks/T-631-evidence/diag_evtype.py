import tkinter as tk, time, sys, ctypes as C
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
btn.bind_all("<ButtonPress>", lambda e: print("press event: type", e.type, "num", e.num, "state", e.state, "widget", e.widget, "x,y", e.x, e.y, flush=True))
def go():
    r.wm_attributes("-topmost",1); r.lift(); r.update(); time.sleep(0.25); r.update()
    bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
    u.SetCursorPos(bx,by); time.sleep(0.1); r.update()
    d=a.INPUT(type=0, u=a.INPUT_UNION(mi=a.MOUSEINPUT(0,0,0,2,0,None))); u.SendInput(1, C.byref(d), C.sizeof(a.INPUT)); time.sleep(0.1); r.update()
    print("after down: relief", btn.cget("relief"), "bw", r.tk.call("set","::tk::Priv(buttonWindow)"), "type of btn", type(btn), flush=True)
    u2=a.INPUT(type=0, u=a.INPUT_UNION(mi=a.MOUSEINPUT(0,0,0,4,0,None))); u.SendInput(1, C.byref(u2), C.sizeof(a.INPUT)); time.sleep(0.2); r.update()
    print("hits", hits["n"], flush=True); r.destroy()
r.after(300, go); r.mainloop()
