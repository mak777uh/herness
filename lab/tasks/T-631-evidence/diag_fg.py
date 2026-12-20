import ctypes as C, tkinter as tk, time
u=C.windll.user32; k=C.windll.kernel32
u.GetForegroundWindow.restype=C.c_void_p
u.GetWindowThreadProcessId.argtypes=[C.c_void_p, C.POINTER(C.c_uint32)]; u.GetWindowThreadProcessId.restype=C.c_uint32
u.AttachThreadInput.argtypes=[C.c_uint32, C.c_uint32, C.c_int]; u.AttachThreadInput.restype=C.c_int
u.SetForegroundWindow.argtypes=[C.c_void_p]; u.SetForegroundWindow.restype=C.c_int
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
btn.bind("<Button-1>", lambda e: print("btn press", flush=True), add="+")
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
top=int(r.wm_frame(), 16); mypid=C.c_uint32(0); fg=u.GetForegroundWindow(); ft=u.GetWindowThreadProcessId(C.c_void_p(fg), C.byref(mypid)); cur=k.GetCurrentThreadId()
print("fg thread", ft, "cur", cur, "attach", u.AttachThreadInput(cur, ft, True))
print("SetForegroundWindow", u.SetForegroundWindow(C.c_void_p(top)))
u.AttachThreadInput(cur, ft, False)
r.update(); time.sleep(0.2); r.update()
print("fg now", u.GetForegroundWindow(), "ours", top)
r.wm_attributes("-topmost",1); r.update(); time.sleep(0.1)
bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
u.SetCursorPos(bx,by); time.sleep(0.08); r.update()
u.mouse_event(2,0,0,0,None); time.sleep(0.08); r.update(); print("during press hits", hits["n"], flush=True); u.mouse_event(4,0,0,0,None); time.sleep(0.3); r.update()
print("after click hits", hits["n"], flush=True)
r.destroy()
