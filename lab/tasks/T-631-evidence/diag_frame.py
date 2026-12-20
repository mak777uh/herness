import ctypes as C, tkinter as tk, time
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
lbl=tk.Label(r,text="old",font=("Segoe UI",11)); lbl.place(x=20,y=20)
b=tk.Frame(r,bg="#e1e1e1",width=64,height=30); b.place(x=20,y=56)
t=tk.Label(b,text="Save",bg="#e1e1e1",font=("Segoe UI",11)); t.place(relx=0.5,rely=0.5,anchor="center")
b.bind("<Button-1>", lambda e: print("FRAME press", e.x, e.y, flush=True))
b.bind("<ButtonRelease-1>", lambda e: (hits.__setitem__("n",hits["n"]+1), lbl.configure(text="Export saved. Invoice 2027."), print("FRAME release → CHANGED", flush=True)))
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
r.wm_attributes("-topmost",1); r.update(); time.sleep(0.1)
bx,by=b.winfo_rootx()+32,b.winfo_rooty()+15
u.SetCursorPos(bx,by); time.sleep(0.05); r.update()
u.mouse_event(2,0,0,0,None); time.sleep(0.08); r.update(); u.mouse_event(4,0,0,0,None); time.sleep(0.25); r.update()
print("hits", hits["n"], "lbl", lbl.cget("text"), flush=True)
r.destroy()
