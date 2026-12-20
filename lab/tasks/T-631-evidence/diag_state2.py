import tkinter as tk, time, sys, ctypes as C
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
u=C.windll.user32; u.GetAsyncKeyState.restype=C.c_short
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
def ev(e): print("event type", e.type, "num", e.num, "state", e.state, bin(e.state), "keysym", e.keysym, "serial", e.serial, flush=True)
btn.bind("<ButtonPress>", ev)
def go():
    r.wm_attributes("-topmost",1); r.lift(); r.update(); time.sleep(0.25); r.update()
    bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
    a.dispatch_click(bx,by); r.after(600, fin)
def fin():
    keys=[vk for vk in range(1,256) if u.GetAsyncKeyState(vk) & 0x8000]
    print("pressed vks now:", keys[:20], "hits", hits["n"], flush=True); r.destroy()
r.after(300, go); r.mainloop()
