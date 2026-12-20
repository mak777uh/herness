import ctypes as C, tkinter as tk, time
u=C.windll.user32
u.WindowFromPoint.argtypes=[C.c_long, C.c_long] if False else None
class POINT(C.Structure): _fields_=[("x", C.c_long), ("y", C.c_long)]
u.WindowFromPoint.argtypes=[POINT]; u.WindowFromPoint.restype=C.c_void_p
u.GetAncestor.argtypes=[C.c_void_p, C.c_uint]; u.GetAncestor.restype=C.c_void_p
u.MoveWindow.argtypes=[C.c_void_p, C.c_int, C.c_int, C.c_int, C.c_int, C.c_int]
hits={"n":0}
r=tk.Tk(); r.title("AV action probe"); r.geometry("520x160+100+100"); r.resizable(False,False); r.configure(bg="#f4f4f4")
lbl=tk.Label(r,text="Export saved. Invoice 2026.",bg="#f4f4f4",fg="#101010",font=("Segoe UI",11)); lbl.place(x=20,y=20)
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), lbl.configure(text="Export saved. Invoice 2027."))); btn.place(x=20,y=56,width=64,height=30)
btn.bind("<Button-1>", lambda e: print("<<Button-1>> on btn at", e.x, e.y))
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.3); r.update()
bx, by = btn.winfo_rootx()+32, btn.winfo_rooty()+15
print("btn hwnd", btn.winfo_id(), "btn rootx/y", btn.winfo_rootx(), btn.winfo_rooty())
print("WindowFromPoint at click:", u.WindowFromPoint(POINT(bx, by)), "root", u.GetAncestor(u.WindowFromPoint(POINT(bx, by)), 2))
u.SetCursorPos(bx, by); time.sleep(0.1); r.update()
print("cursor after set:", u.WindowFromPoint(POINT(bx, by)))
# try mouse_event
u.mouse_event.argtypes=[C.c_uint, C.c_uint, C.c_uint, C.c_uint, C.c_void_p]
u.mouse_event(2, 0, 0, 0, None); time.sleep(0.05); r.update(); u.mouse_event(4, 0, 0, 0, None); time.sleep(0.2); r.update()
print("after mouse_event: hits", hits["n"], "text", lbl.cget("text"))
# try direct event_generate for diagnosis only
btn.event_generate("<Button-1>", x=32, y=15); btn.event_generate("<ButtonRelease-1>", x=32, y=15); r.update(); time.sleep(0.1); r.update()
print("after event_generate: hits", hits["n"], "text", lbl.cget("text"))
r.destroy()
