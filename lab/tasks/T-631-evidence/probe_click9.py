import ctypes as C, tkinter as tk, time, sys
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV action probe"); r.geometry("520x160+100+100"); r.resizable(False,False); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1))); btn.place(x=20,y=56,width=64,height=30)
btn.bind("<ButtonPress-1>", lambda e: print(" BP", e.x, e.y)); btn.bind("<ButtonRelease-1>", lambda e: print(" BR", e.x, e.y)); btn.bind("<Enter>", lambda e: print(" ENTER"))
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
r.wm_attributes("-topmost", 1); r.update(); time.sleep(0.15); r.update()
bx, by = btn.winfo_rootx()+32, btn.winfo_rooty()+15
u.SetCursorPos(bx, by); time.sleep(0.1); r.update()
print("cursor key state", u.GetAsyncKeyState(1), "state", r.state())
# use mouse_event through WinDLL(user32) ctypes
u.mouse_event.argtypes=[C.c_uint, C.c_uint, C.c_uint, C.c_uint, C.c_void_p]
t=time.time()
u.mouse_event(0x0002, 0, 0, 0, None)  # LEFTDOWN
for i in range(10): r.update(); time.sleep(0.02)
print("down key state", u.GetAsyncKeyState(1))
u.mouse_event(0x0004, 0, 0, 0, None)
for i in range(30): r.update(); time.sleep(0.02)
print("hits", hits["n"])
r.destroy()
