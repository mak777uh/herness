import ctypes as C, time, tkinter as tk
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.resizable(False,False); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: hits.__setitem__("n",hits["n"]+1)); btn.place(x=20,y=56,width=64,height=30)
btn.bind("<ButtonPress-1>", lambda e: print("PRESS", flush=True)); btn.bind("<ButtonRelease-1>", lambda e: print("RELEASE", flush=True)); btn.bind("<Enter>", lambda e: print("ENTER", flush=True))
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
r.wm_attributes("-topmost",1); r.update(); time.sleep(0.15); r.update()
try: r.focus_force()
except Exception as e: print("ff err", e)
r.update(); time.sleep(0.1); r.update()
bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
u.SetCursorPos(bx,by); time.sleep(0.1); r.update()
print("focus", r.tk.call("focus"), "fg", u.GetForegroundWindow(), "top", r.wm_frame(), flush=True)
u.mouse_event(2,0,0,0,None); time.sleep(0.08); r.update(); u.mouse_event(4,0,0,0,None); time.sleep(0.3); r.update()
print("after click hits", hits["n"], "focus", r.tk.call("focus"), flush=True)
r.destroy()
