import tkinter as tk, time, sys, ctypes as C
from tkinter import ttk
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
b2=ttk.Button(r,text="Save",command=lambda: (hits.__setitem__("n",hits["n"]+1), print("TTK CMD fired", flush=True))); b2.place(x=20,y=56,width=64,height=30)
b2.bind("<ButtonPress>", lambda e: print("ttk ButtonPress state", e.state, flush=True))
b2.bind("<Button-1>", lambda e: print("ttk Button-1 fired", flush=True))
def go():
    r.wm_attributes("-topmost",1); r.lift(); r.update(); time.sleep(0.25); r.update()
    bx,by=b2.winfo_rootx()+32,b2.winfo_rooty()+15
    a.dispatch_click(bx,by); r.after(600, fin)
def fin(): print("hits", hits["n"], flush=True); r.destroy()
r.after(300, go); r.mainloop()
