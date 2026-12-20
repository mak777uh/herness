import tkinter as tk, time, sys
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
r.bind_all("<ButtonPress-1>", lambda e: print("ALL press", e.widget, flush=True))
def go():
    r.wm_attributes("-topmost",1); r.update()
    bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
    d=a.dispatch_click(bx,by); print("dispatch", d["ms"], d["cursor"], d["sent_down"], d["sent_up"], flush=True)
    r.after(500, fin)
def fin():
    print("hits", hits["n"], flush=True); r.destroy()
r.after(400, go); r.mainloop()
