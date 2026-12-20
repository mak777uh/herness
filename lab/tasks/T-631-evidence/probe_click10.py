import ctypes as C, tkinter as tk, time
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV action probe"); r.geometry("520x160+100+100"); r.resizable(False,False); r.configure(bg="#f4f4f4")
lbl=tk.Label(r,text="export",font=("Segoe UI",11)); lbl.place(x=20,y=120)
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), lbl.configure(text="SAVED"))); btn.place(x=20,y=56,width=64,height=30)
for s in ("<ButtonPress-1>","<ButtonRelease-1>","<Enter>","<Leave>","<Enter>","<FocusIn>"):
    btn.bind(s, lambda e, s=s: print(" event", s, e.x, e.y), add="+")
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
r.wm_attributes("-topmost", 1); r.update(); time.sleep(0.15); r.update()
print("rootxy", r.winfo_rootx(), r.winfo_rooty(), "btn root", btn.winfo_rootx(), btn.winfo_rooty())
bx, by = btn.winfo_rootx()+32, btn.winfo_rooty()+15
u.SetCursorPos(bx, by); time.sleep(0.1); r.update()
print("cursor pos", end=" "); p=(C.c_long*2)(); u.GetCursorPos(C.byref(p)); print(list(p))
u.mouse_event(0x0002, 0, 0, 0, None)
for i in range(20): r.update(); time.sleep(0.02); print(" after down i", i, "hits", hits["n"]) if i in (0,19) else None
u.mouse_event(0x0004, 0, 0, 0, None)
for i in range(40): r.update(); time.sleep(0.02)
print("hits", hits["n"], "lbl", lbl.cget("text"))
r.destroy()
