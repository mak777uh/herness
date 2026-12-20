import ctypes as C, tkinter as tk, time
u=C.windll.user32
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
fr=tk.Frame(r,bg="#e1e1e1",width=100,height=40); fr.place(x=20,y=56)
r.bind_all("<Button-1>", lambda e: print("ALL press widget=", e.widget, "x,y", e.x, e.y, flush=True))
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
r.wm_attributes("-topmost",1); r.update(); time.sleep(0.1)
for (x,y) in ((30,60),(300,100)):
    bx,by=r.winfo_rootx()+x,r.winfo_rooty()+y
    u.SetCursorPos(bx,by); time.sleep(0.05); r.update()
    u.mouse_event(2,0,0,0,None); time.sleep(0.05); r.update(); u.mouse_event(4,0,0,0,None); time.sleep(0.2); r.update()
print("done", flush=True); r.destroy()
