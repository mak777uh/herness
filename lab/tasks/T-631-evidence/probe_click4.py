import ctypes as C, tkinter as tk, time, sys
u=C.windll.user32
class POINT(C.Structure): _fields_=[("x", C.c_long), ("y", C.c_long)]
u.WindowFromPoint.argtypes=[POINT]; u.WindowFromPoint.restype=C.c_void_p
u.GetWindowTextW.argtypes=[C.c_void_p, C.c_wchar_p, C.c_int]
u.GetClassNameW.argtypes=[C.c_void_p, C.c_wchar_p, C.c_int]
def describe(h):
    buf=C.create_unicode_buffer(256); u.GetWindowTextW(h, buf, 256); cls=C.create_unicode_buffer(256); u.GetClassNameW(h, cls, 256); return buf.value, cls.value
r=tk.Tk(); r.title("AV action probe"); r.geometry("520x160+100+100"); r.resizable(False,False); r.configure(bg="#f4f4f4")
b=tk.Button(r,text="Save"); b.place(x=20,y=56,width=64,height=30)
r.update_idletasks(); r.deiconify(); r.update(); r.lift(); time.sleep(0.3); r.update()
bx, by = b.winfo_rootx()+32, b.winfo_rooty()+15
for p in ((bx,by),(300,300),(5,5),(1100,200)):
    h=u.WindowFromPoint(POINT(*p)); print("point", p, "->", h, describe(h)); 
print("our root hwnd", r.wm_frame(), "title", describe(int(r.wm_frame(),16) if isinstance(r.wm_frame(),str) else r.wm_frame()))
r.destroy()
