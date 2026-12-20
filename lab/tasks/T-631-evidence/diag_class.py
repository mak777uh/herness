import ctypes as C, tkinter as tk, time
r=tk.Tk(); r.geometry("520x160+100+100")
b=tk.Button(r,text="Save"); b.place(x=20,y=56,width=64,height=30)
r.update()
print("winfo_class", b.winfo_class(), "tk path", b, "mapped", b.winfo_ismapped(), "viewable", b.winfo_viewable(), "geometry", b.winfo_geometry())
print("bindtags", b.bindtags(), "bind Button-1", r.tk.call("bind", "Button", "<Button-1>")[:40])
r.destroy()
