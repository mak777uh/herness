import ctypes as C, time, tkinter as tk
u=C.windll.user32
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
hits={"n":0}
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD", flush=True))); btn.place(x=20,y=56,width=64,height=30)
btn.bind_all("<Button-1>", lambda e: print("ALL press", flush=True))
r.update_idletasks(); r.deiconify()
def click():
    r.wm_attributes("-topmost",1); r.update_idletasks(); r.update()
    bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
    u.SetCursorPos(bx,by); time.sleep(0.1)
    u.mouse_event(2,0,0,0,None); time.sleep(0.06); u.mouse_event(4,0,0,0,None)
    r.after(300, finish)
def finish():
    print("within mainloop: hits", hits["n"], "buttonWindow", r.tk.call("set","::tk::Priv(buttonWindow)"), flush=True)
    r.destroy()
r.after(300, click)
r.mainloop()
