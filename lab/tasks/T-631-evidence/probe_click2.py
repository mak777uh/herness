import ctypes as C, tkinter as tk, time, sys
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
print("sizes: INPUT", C.sizeof(a.INPUT), "MOUSEINPUT", C.sizeof(a.MOUSEINPUT), "UNION", C.sizeof(a.INPUT_UNION), "c_void_p", C.sizeof(C.c_void_p))
u=C.windll.user32
u.SendInput.argtypes=[C.c_uint32, C.c_void_p, C.c_int]; u.SendInput.restype=C.c_uint32
hits={"n":0}
r=tk.Tk(); r.title("AV action probe"); r.geometry("520x160+100+100"); r.resizable(False,False); r.configure(bg="#f4f4f4")
lbl=tk.Label(r,text="Export saved. Invoice 2026.",bg="#f4f4f4",fg="#101010",font=("Segoe UI",11)); lbl.place(x=20,y=20)
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), lbl.configure(text="Export saved. Invoice 2027."))); btn.place(x=20,y=56,width=64,height=30)
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.3); r.update()
bx, by = btn.winfo_rootx()+32, btn.winfo_rooty()+15
print("click at", bx, by, "cursor setup", u.SetCursorPos(bx, by))
# try with SendInput using proper argtypes void_p
down=a.INPUT(type=0, u=a.INPUT_UNION(mi=a.MOUSEINPUT(0,0,0,2,0,None)))
up=a.INPUT(type=0, u=a.INPUT_UNION(mi=a.MOUSEINPUT(0,0,0,4,0,None)))
n1=u.SendInput(1, C.byref(down), C.sizeof(a.INPUT)); time.sleep(0.05); n2=u.SendInput(1, C.byref(up), C.sizeof(a.INPUT))
print("sent", n1, n2, "err", C.get_last_error())
for i in range(10): r.update(); time.sleep(0.05)
print("hits", hits["n"], "text", lbl.cget("text"))
# try WM_LBUTTONDOWN/UP posted directly to button child hwnd
bh = btn.winfo_id(); u.PostMessageW.argtypes=[C.c_void_p, C.c_uint, C.c_uint, C.c_void_p]
print("btn hwnd", bh)
u.PostMessageW(bh, 0x0201, 1, C.c_void_p((15 << 16) | 32)); time.sleep(0.05); u.PostMessageW(bh, 0x0202, 0, C.c_void_p((15 << 16) | 32))
for i in range(10): r.update(); time.sleep(0.05)
print("after PostMessage: hits", hits["n"], "text", lbl.cget("text"))
r.destroy()
