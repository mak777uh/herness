import ctypes as C, tkinter as tk, time, os, sys
sys.path.insert(0, r"C:\111\herness")
u=C.windll.user32
u.GetParent.argtypes=[C.c_void_p]; u.GetParent.restype=C.c_void_p
u.GetWindowRect.argtypes=[C.c_void_p, C.POINTER(C.c_long*4)]
r=tk.Tk(); r.title("AV shell action"); r.geometry("520x160+100+100"); r.resizable(False,False); r.configure(bg="#f4f4f4")
hit={"n":0}
b=tk.Button(r, text="Save", command=lambda: hit.__setitem__("n", hit["n"]+1)); b.place(x=20,y=56,width=64,height=30)
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
hwnd=int(r.winfo_id()); top=u.GetParent(C.c_void_p(hwnd))
rc=(C.c_long*4)(); u.GetWindowRect(C.c_void_p(top), C.byref(rc))
print("child hwnd", hwnd, "top", top, "top rect", list(rc), "rootx/y", r.winfo_rootx(), r.winfo_rooty(), "w/h", r.winfo_width(), r.winfo_height(), "btn", b.winfo_rootx(), b.winfo_rooty(), b.winfo_width(), b.winfo_height())
print("IsWindow top", u.IsWindow(C.c_void_p(top)), "visible", u.IsWindowVisible(C.c_void_p(top)))
r.destroy()
