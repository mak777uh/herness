import ctypes as C, tkinter as tk, time
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
r.bind_all("<ButtonPress-1>", lambda e: print("ALL press", e.widget, e.x, e.y, flush=True))
r.bind_all("<ButtonRelease-1>", lambda e: print("ALL release", e.widget, e.x, e.y, flush=True))
state={"tick":0}
def tick():
    state["tick"]+=1
    bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
    if state["tick"]==3: r.wm_attributes("-topmost",1); r.update()
    if state["tick"]==5: u.SetCursorPos(bx,by)
    if state["tick"]==8: u.mouse_event(2,0,0,0,None)
    if state["tick"]==12: u.mouse_event(4,0,0,0,None)
    if state["tick"]==20: print("final hits", hits["n"], flush=True)
    if state["tick"]<24: r.after(60, tick)
    else: r.destroy()
r.after(100, tick); r.mainloop()
