import ctypes as C, tkinter as tk, time
u=C.windll.user32
class POINT(C.Structure): _fields_=[("x", C.c_long), ("y", C.c_long)]
u.WindowFromPoint.argtypes=[POINT]; u.WindowFromPoint.restype=C.c_void_p
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD", flush=True))); btn.place(x=20,y=56,width=64,height=30)
r.bind_all("<Button-1>", lambda e: print("ALL press", flush=True))
def go():
    r.wm_attributes("-topmost",1); r.update()
    bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
    h=u.WindowFromPoint(POINT(bx,by)); print("click point hwnd", h, "btn hwnd", btn.winfo_id(), flush=True)
    u.SetCursorPos(bx,by); time.sleep(0.1); r.update()
    u.mouse_event(2,0,0,0,None); time.sleep(0.08); r.update(); u.mouse_event(4,0,0,0,None); time.sleep(0.3); r.update()
    print("hits", hits["n"], "relief", btn.cget("relief"), flush=True); r.destroy()
r.after(300, go); r.mainloop()
