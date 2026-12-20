import ctypes as C, tkinter as tk, time
u=C.windll.user32
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
hits={"n":0}
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
r.bind_all("<Button-1>", lambda e: print("ALL press", e.widget, flush=True))
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.3); r.update()
bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
print("click point check:") 
class POINT(C.Structure): _fields_=[("x", C.c_long), ("y", C.c_long)]
u.WindowFromPoint.argtypes=[POINT]; u.WindowFromPoint.restype=C.c_void_p
print("hwnd under point:", u.WindowFromPoint(POINT(bx,by)), "our btn", btn.winfo_id(), "fg", u.GetForegroundWindow(), flush=True)
u.SetCursorPos(bx,by); time.sleep(0.1); r.update()
u.mouse_event(2,0,0,0,None); time.sleep(0.1); r.update(); u.mouse_event(4,0,0,0,None); time.sleep(0.3); r.update()
print("hits", hits["n"], flush=True); r.destroy()
