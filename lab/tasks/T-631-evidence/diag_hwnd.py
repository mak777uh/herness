import ctypes as C, tkinter as tk, time
u=C.windll.user32
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
hits={"n":0}
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD", flush=True))); btn.place(x=20,y=56,width=64,height=30)
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
def cn(h):
    cls=C.create_unicode_buffer(64); u.GetClassNameW(C.c_void_p(h), cls, 64); return cls.value
hid=int(r.winfo_id()); b=int(btn.winfo_id()); print("root hwnd", hid, cn(hid), "btn hwnd", b, cn(b), "winfo_children hwnds", [w.winfo_id() for w in r.winfo_children()])
# tk.Button path class name? print widget class
print("btn class", btn.winfo_class(), "root class", r.winfo_class())
u.PostMessageW.argtypes=[C.c_void_p, C.c_uint, C.c_uint, C.c_long]; u.PostMessageW.restype=C.c_int
lp=(15<<16)|32
print("post to btn", u.PostMessageW(b, 0x0201, 1, lp)); time.sleep(0.05); r.update(); print("relief after down", btn.cget("relief"))
print("post up", u.PostMessageW(b, 0x0202, 0, lp)); time.sleep(0.2); r.update(); print("hits", hits["n"])
r.destroy()
