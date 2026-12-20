import ctypes as C, tkinter as tk, time
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
r.bind_all("<ButtonPress-1>", lambda e: print("ALL press", e.widget, e.x, e.y, flush=True))
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.3); r.update()
r.wm_attributes("-topmost",1); r.update(); time.sleep(0.2); r.update()
sw, sh = r.winfo_screenwidth(), r.winfo_screenheight()
bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
nx = int(bx * 65535 / sw); ny = int(by * 65535 / sh)
class MI(C.Structure): _fields_=[("dx",C.c_long),("dy",C.c_long),("mouseData",C.c_uint32),("dwFlags",C.c_uint32),("time",C.c_uint32),("dwExtraInfo",C.c_void_p)]
class INP(C.Structure): _fields_=[("type",C.c_uint32),("mi",MI),("pad",C.c_byte*8)]
def send(flags, dx, dy):
    i=INP(); i.type=0; i.mi=MI(dx,dy,0,flags,0,None); return u.SendInput(1, C.byref(i), C.sizeof(INP))
u.SendInput.argtypes=[C.c_uint, C.c_void_p, C.c_int]
print("abs move", send(0x0001|0x8000, nx, ny)); time.sleep(0.05); r.update()
p=(C.c_long*2)(); u.GetCursorPos(C.byref(p)); print("cursor now", list(p), "target", bx, by)
print("down", send(0x0002, 0,0)); time.sleep(0.08); r.update(); print("up", send(0x0004, 0,0)); time.sleep(0.3); r.update()
print("hits", hits["n"], flush=True); r.destroy()
