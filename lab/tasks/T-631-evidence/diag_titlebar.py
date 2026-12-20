import ctypes as C, tkinter as tk, time
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+200+200"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
r.bind_all("<Button-1>", lambda e: print("ALL press", e.widget, flush=True))
r.bind_all("<ButtonRelease-1>", lambda e: print("ALL release", e.widget, flush=True))
r.bind_all("<FocusIn>", lambda e: print("FOCUSIN", e.widget, flush=True))
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.3); r.update()
r.wm_attributes("-topmost",1); r.update(); time.sleep(0.15); r.update()
# click title bar first (activate)
tx, ty = r.winfo_rootx()+100, r.winfo_rooty()-15
u.SetCursorPos(tx,ty); time.sleep(0.05); u.mouse_event(2,0,0,0,None); time.sleep(0.05); u.mouse_event(4,0,0,0,None); time.sleep(0.2); r.update()
print("after titlebar click fg==ourstop?", u.GetForegroundWindow()==int(r.wm_frame(),16), "focus", r.tk.call("focus"), flush=True)
bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
u.SetCursorPos(bx,by); time.sleep(0.05); u.mouse_event(2,0,0,0,None); time.sleep(0.08); r.update(); u.mouse_event(4,0,0,0,None); time.sleep(0.3); r.update()
print("hits", hits["n"], flush=True); r.destroy()
