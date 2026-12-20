import ctypes as C, time, tkinter as tk
u=C.windll.user32
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
lbl=tk.Label(r,text="press test",font=("Segoe UI",11)); lbl.place(x=20,y=20)
r.bind_all("<Button-1>", lambda e: print("root ANY press", flush=True))
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
print("winfo ismapped", r.winfo_ismapped(), "viewable", r.winfo_viewable(), "rootxy", r.winfo_rootx(), r.winfo_rooty())
bx,by=r.winfo_rootx()+50, r.winfo_rooty()+50
u.SetCursorPos(bx,by); time.sleep(0.05); r.update()
u.mouse_event(2,0,0,0,None); time.sleep(0.05); r.update(); u.mouse_event(4,0,0,0,None); time.sleep(0.2); r.update()
print("done no topmost")
r.wm_attributes("-topmost",1); r.update(); time.sleep(0.1); r.update()
u.mouse_event(2,0,0,0,None); time.sleep(0.05); r.update(); u.mouse_event(4,0,0,0,None); time.sleep(0.2); r.update()
print("done topmost")
r.destroy()
