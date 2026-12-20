import tkinter as tk, time, sys, ctypes as C
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
u=C.windll.user32
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: print("CMD", flush=True)); btn.place(x=20,y=56,width=64,height=30)
btn.bind("<ButtonPress>", lambda e: print("widget ButtonPress fired", flush=True))
btn.bind("<Button-1>", lambda e: print("widget Button-1 fired", flush=True))
btn.bind("<ButtonRelease>", lambda e: print("widget ButtonRelease fired", flush=True))
r.tk.call("bind","all","<ButtonPress>","+puts ALL_PRESS_TCL")
def go():
    r.wm_attributes("-topmost",1); r.lift(); r.update(); time.sleep(0.25); r.update()
    bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
    a.dispatch_click(bx,by); r.after(600, fin)
def fin(): r.destroy()
r.after(300, go); r.mainloop()
