import tkinter as tk, time, sys, ctypes as C
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
u=C.windll.user32
print("SwapMouseButton state (GetSystemMetrics 23):", u.GetSystemMetrics(23), flush=True)
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
btn.bind("<ButtonPress>", lambda e: print("press num", e.num, "state", e.state, flush=True))
def go():
    r.wm_attributes("-topmost",1); r.lift(); r.update(); time.sleep(0.25); r.update()
    bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
    u.SetCursorPos(bx,by); time.sleep(0.05); r.update()
    u.mouse_event(2,0,0,0,None); time.sleep(0.05); r.update(); u.mouse_event(4,0,0,0,None); time.sleep(0.3); r.update()
    print("after LEFTDOWN/UP: hits", hits["n"], flush=True)
    # swapped buttons: right-button flags may act as primary
    u.mouse_event(0x0008,0,0,0,None); time.sleep(0.06); r.update(); u.mouse_event(0x0010,0,0,0,None); time.sleep(0.3); r.update()
    print("after RIGHTDOWN/UP: hits", hits["n"], flush=True)
    r.after(200, r.destroy)
r.after(300, go); r.mainloop()
