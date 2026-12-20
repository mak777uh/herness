import tkinter as tk, time, sys, ctypes as C
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
r.bind_all("<Button-1>", lambda e: print("ALL Button-1", e.widget, e.x, e.y, flush=True)); r.bind_all("<ButtonPress>", lambda e: print("ALL Press any", e.widget, flush=True))
def go():
    r.wm_attributes("-topmost",1); r.lift(); r.update(); time.sleep(0.25); r.update()
    bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
    print("fg==top", u.GetForegroundWindow()==int(r.wm_frame(),16), flush=True)
    u.SetCursorPos(bx,by); time.sleep(0.1); r.update()
    d=a.INPUT(type=0, u=a.INPUT_UNION(mi=a.MOUSEINPUT(0,0,0,2,0,None))); n1=u.SendInput(1, C.byref(d), C.sizeof(a.INPUT)); time.sleep(0.1); r.update()
    u2=a.INPUT(type=0, u=a.INPUT_UNION(mi=a.MOUSEINPUT(0,0,0,4,0,None))); n2=u.SendInput(1, C.byref(u2), C.sizeof(a.INPUT)); time.sleep(0.3); r.update()
    print("n1 n2", n1, n2, "hits", hits["n"], flush=True); r.destroy()
r.after(300, go); r.mainloop()
