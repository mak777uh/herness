import ctypes as C, tkinter as tk, time
u=C.windll.user32
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
r.bind("<Button-1>", lambda e: print("ROOT press", e.widget, e.x, e.y, flush=True))
r.bind("<ButtonRelease-1>", lambda e: print("ROOT release", e.widget, flush=True))
r.bind("<B1-Motion>", lambda e: print("ROOT b1motion", e.widget, flush=True))
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
r.wm_attributes("-topmost",1); r.update(); time.sleep(0.1)
bx,by=r.winfo_rootx()+300,r.winfo_rooty()+100
u.SetCursorPos(bx,by); time.sleep(0.1); r.update()
u.mouse_event(2,0,0,0,None); time.sleep(0.1); r.update(); u.mouse_event(4,0,0,0,None); time.sleep(0.3); r.update()
print("done", flush=True); r.destroy()
