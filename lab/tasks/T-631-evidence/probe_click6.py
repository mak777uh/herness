import ctypes as C, tkinter as tk, time, sys
u=C.windll.user32
class POINT(C.Structure): _fields_=[("x", C.c_long), ("y", C.c_long)]
u.WindowFromPoint.argtypes=[POINT]; u.WindowFromPoint.restype=C.c_void_p
u.GetAncestor.argtypes=[C.c_void_p, C.c_uint]; u.GetAncestor.restype=C.c_void_p
r=tk.Tk(); r.title("AV action probe"); r.geometry("520x160+100+100"); r.resizable(False,False); r.configure(bg="#f4f4f4")
tk.Button(r,text="Save").place(x=20,y=56,width=64,height=30)
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.3); r.update()
hwnd=int(r.winfo_id())
def anc(h):
    out=[]
    for ga in (0,2,4,5):
        a=u.GetAncestor(h,ga); out.append(a)
    return out
print("our hwnd", hwnd, "ancestors", anc(hwnd), "point hwnds", u.WindowFromPoint(POINT(160,202)), u.WindowFromPoint(POINT(400,200)))
for fn in ("IsWindowVisible","IsIconic","IsZoomed"):
    f=getattr(u,fn); f.argtypes=[C.c_void_p]; print(fn, f(C.c_void_p(hwnd)))
print("GetWindowLong style", hex(u.GetWindowLongW(C.c_void_p(hwnd), -16) & 0xffffffff))
r.destroy()
