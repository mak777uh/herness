import ctypes as C, tkinter as tk, time
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
u.SendMessageW.argtypes=[C.c_void_p, C.c_uint, C.c_void_p, C.c_void_p]; u.SendMessageW.restype=C.c_void_p
u.PostMessageW.argtypes=[C.c_void_p, C.c_uint, C.c_uint, C.c_long]
bh=btn.winfo_id()
print("BM_CLICK to Button hwnd", bh, "->", u.SendMessageW(bh, 0x00F5, None, None)); time.sleep(0.1); r.update(); print("hits", hits["n"], flush=True)
# Try to button's parent (TkChild) maybe Tk button is actually a Tk-drawn widget not Win32 button: class earlier was "Button"?? weird; print class of root and btn
cls=C.create_unicode_buffer(64); u.GetClassNameW(C.c_void_p(bh), cls, 64); print("btn win class", cls.value)
r.destroy()
