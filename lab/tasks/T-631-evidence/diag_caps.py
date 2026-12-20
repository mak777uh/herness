import tkinter as tk, time, sys, ctypes as C
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
btn.bind("<Button-1>", lambda e: print("Button-1 fired", e.state, flush=True)); btn.bind("<ButtonPress>", lambda e: print("ButtonPress fired state", e.state, flush=True))
def go():
    r.wm_attributes("-topmost",1); r.lift(); r.update(); time.sleep(0.25); r.update()
    u.keybd_event(0x14, 0, 0, 0); time.sleep(0.03); u.keybd_event(0x14, 0, 2, 0); time.sleep(0.1)
    bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
    a.dispatch_click(bx,by); r.after(600, fin)
def fin(): print("hits", hits["n"], "caps state", u.GetKeyState(0x14), flush=True); r.destroy()
r.after(300, go); r.mainloop()
