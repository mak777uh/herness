import ctypes as C, tkinter as tk, time
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV action probe"); r.geometry("520x160+100+100"); r.resizable(False,False); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired"))); btn.place(x=20,y=56,width=64,height=30)
btn.bind("<<Invoke>>", lambda e: print("<<Invoke>> event")); btn.configure(takefocus=1)
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
r.wm_attributes("-topmost", 1); r.update(); time.sleep(0.15); r.update()
print("focus", r.focus_get())
bx, by = btn.winfo_rootx()+32, btn.winfo_rooty()+15
u.SetCursorPos(bx, by); time.sleep(0.1); r.update()
# Try SendMessage WM_LBUTTONDOWN directly to button's window via PostMessage with proper coords
bh = btn.winfo_id()
u.PostMessageW.argtypes=[C.c_void_p, C.c_uint, C.c_uint, C.c_void_p]
print("post down", u.PostMessageW(bh, 0x0201, 0x0001, C.c_void_p((15 << 16) | 32)))
time.sleep(0.1); r.update()
print("post up", u.PostMessageW(bh, 0x0202, 0, C.c_void_p((15 << 16) | 32))); time.sleep(0.2); r.update()
print("hits", hits["n"])
# also try SetActiveWindow
r.destroy()
