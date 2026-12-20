import tkinter as tk, time, sys, ctypes as C
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
def go():
    r.wm_attributes("-topmost",1); r.lift(); r.update(); time.sleep(0.25); r.update()
    bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
    a.dispatch_click(bx,by); r.after(400, clear)
def clear():
    # clear stuck modifier states in this thread queue
    ks=(C.c_ubyte*256)(); u.GetKeyboardState(ks)
    for vk in (0x10,0x11,0x12,0xA0,0xA1,0xA2,0xA3,0xA4,0xA5): ks[vk]=0
    print("SetKeyboardState", u.SetKeyboardState(ks), flush=True); r.update()
    bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
    a.dispatch_click(bx,by); r.after(500, fin)
def fin(): print("hits", hits["n"], "fg==top", u.GetForegroundWindow()==int(r.wm_frame(),16), flush=True); r.destroy()
r.after(300, go); r.mainloop()
