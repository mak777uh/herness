import tkinter as tk, time, sys, ctypes as C
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
w=str(btn)
r.tk.call("bind", w, "<Button-1>", "+if {1} {puts INSTANCE_PRESS}")
r.tk.call("bind", "Button", "<Button-1>", "+puts CLASS_PRESS_AFTER")
r.tk.call("bind", w, "<Button-1>", "puts SECOND || continue")
print("bind w:", r.tk.call("bind", w)[:200])
def go():
    r.wm_attributes("-topmost",1); r.lift(); r.update(); time.sleep(0.25); r.update()
    bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
    a.dispatch_click(bx,by); r.after(600, fin)
def fin():
    print("hits", hits["n"], flush=True); r.destroy()
r.after(300, go); r.mainloop()
