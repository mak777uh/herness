import tkinter as tk, time, sys, ctypes as C
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
btn.bind_all("<Button-1>", lambda e: print("ALL Button-1", e.widget, e.x, e.y, flush=True))
btn.bind_all("<Enter>", lambda e: print("ALL enter", e.widget, flush=True))
def go():
    r.wm_attributes("-topmost",1); r.lift(); r.update(); time.sleep(0.25); r.update()
    bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
    d=a.dispatch_click(bx,by); r.after(500, second)
def second():
    print("focus", r.focus_get(), "Priv(window)", r.tk.call("set","::tk::Priv(window)"), "fg==top", u.GetForegroundWindow()==int(r.wm_frame(),16), flush=True)
    bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
    u.SetCursorPos(bx,by); time.sleep(0.05); r.update(); u.mouse_event(1,1,0,0,None); time.sleep(0.05); r.update()
    u.mouse_event(2,0,0,0,None); time.sleep(0.08); r.update(); print("down relief", btn.cget("relief"), "hits", hits["n"], flush=True); u.mouse_event(4,0,0,0,None); time.sleep(0.3); r.update()
    print("hits", hits["n"], "Priv(window)", r.tk.call("set","::tk::Priv(window)"), "buttonWindow", r.tk.call("set","::tk::Priv(buttonWindow)"), flush=True); r.destroy()
r.after(300, go); r.mainloop()
