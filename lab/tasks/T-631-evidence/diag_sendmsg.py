import ctypes as C, tkinter as tk, time
from ctypes import wintypes as W
u=C.windll.user32
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
hits={"n":0}
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD", flush=True))); btn.place(x=20,y=56,width=64,height=30)
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
bh=btn.winfo_id(); print("button hwnd", bh, "class", end=" ")
cls=C.create_unicode_buffer(64); u.GetClassNameW(C.c_void_p(bh), cls, 64); print(cls.value)
u.SendMessageTimeoutW.argtypes=[C.c_void_p, C.c_uint, W.WPARAM, W.LPARAM, C.c_uint, C.c_uint, C.POINTER(C.c_size_t or W.WPARAM)]; u.SendMessageTimeoutW.restype=W.LPARAM
res=C.c_size_t(0)
lp=(15<<16)|32
print("WM_LBUTTONDOWN SendMessageTimeout", u.SendMessageTimeoutW(bh, 0x0201, 1, lp, 2, 1000, C.byref(res)), "err", C.get_last_error(), "buttonWindow", r.tk.call("set","::tk::Priv(buttonWindow)") if False else "")
r.update()
print("relief", btn.cget("relief"))
u.SendMessageTimeoutW(bh, 0x0202, 0, lp, 2, 1000, C.byref(res)); r.update(); time.sleep(0.1); r.update(); print("hits", hits["n"])
r.destroy()
