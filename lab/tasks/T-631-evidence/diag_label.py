import ctypes as C, tkinter as tk, time
u=C.windll.user32
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
lb=tk.Label(r,text="press me",font=("Segoe UI",11)); lb.place(x=20,y=20); lb.bind("<Button-1>", lambda e: print("LABEL press fired", e.x, e.y, flush=True))
lb.bind("<ButtonRelease-1>", lambda e: print("LABEL release fired", flush=True))
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
r.wm_attributes("-topmost",1); r.update(); time.sleep(0.1)
bx,by=lb.winfo_rootx()+20,lb.winfo_rooty()+8
u.SetCursorPos(bx,by); time.sleep(0.1); r.update()
u.mouse_event(2,0,0,0,None); time.sleep(0.1); r.update(); u.mouse_event(4,0,0,0,None); time.sleep(0.3); r.update()
print("done", flush=True); r.destroy()
