import ctypes as C, tkinter as tk, time
u=C.windll.user32
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
hits={"n":0}
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
btn.bind("<Enter>", lambda e: print("ENTER"))
btn.bind("<Leave>", lambda e: print("LEAVE"))
btn.bind("<Button-1>", lambda e: print("PRESS"))
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
r.wm_attributes("-topmost",1); r.update(); r.focus_force(); r.update(); time.sleep(0.15); r.update()
bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
u.SetCursorPos(bx,by); time.sleep(0.1); r.update(); print("hover done", flush=True)
u.mouse_event(2,0,0,0,None); time.sleep(0.1); r.update(); print("press done", flush=True); u.mouse_event(4,0,0,0,None); time.sleep(0.3); r.update()
print("hits", hits["n"], "focus_get", r.focus_get(), flush=True)
r.destroy()
