import ctypes as C, tkinter as tk, time
u=C.windll.user32; k=C.windll.kernel32
u.GetForegroundWindow.restype=C.c_void_p
u.GetWindowThreadProcessId.argtypes=[C.c_void_p, C.POINTER(C.c_uint32)]; u.GetWindowThreadProcessId.restype=C.c_uint32
u.AttachThreadInput.argtypes=[C.c_uint32, C.c_uint32, C.c_int]; u.SetForegroundWindow.argtypes=[C.c_void_p]
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
r.bind_all("<Button-1>", lambda e: print("ALL Button-1", e.widget, e.x, e.y, flush=True))
r.bind_all("<ButtonRelease-1>", lambda e: print("ALL Release", e.widget, e.x, e.y, flush=True))
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
top=int(r.wm_frame(), 16); pid=C.c_uint32(0); fg=u.GetForegroundWindow(); ft=u.GetWindowThreadProcessId(C.c_void_p(fg), C.byref(pid)); cur=k.GetCurrentThreadId()
u.AttachThreadInput(cur, ft, True); u.SetForegroundWindow(C.c_void_p(top)); u.AttachThreadInput(cur, ft, False)
r.wm_attributes("-topmost",1); r.update(); time.sleep(0.1)
print("fg ours?", u.GetForegroundWindow()==top, flush=True)
bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
u.SetCursorPos(bx,by); time.sleep(0.08); r.update()
u.mouse_event(2,0,0,0,None); time.sleep(0.08); r.update(); u.mouse_event(4,0,0,0,None); time.sleep(0.3); r.update()
print("hits", hits["n"], flush=True)
r.destroy()
