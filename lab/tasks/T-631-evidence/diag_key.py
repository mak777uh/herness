import ctypes as C, tkinter as tk, time
u=C.windll.user32
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
e=tk.Entry(r,font=("Segoe UI",11)); e.place(x=20,y=20,width=300,height=26); e.focus_set()
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
r.wm_attributes("-topmost",1); r.update(); time.sleep(0.1)
print("focus get", r.focus_get())
# send key A with keybd_event
u.keybd_event(0x41, 0, 0, 0); time.sleep(0.05); u.keybd_event(0x41, 0, 2, 0); time.sleep(0.2); r.update()
print("entry after key A:", repr(e.get()), flush=True)
# try mouse hover: bind Motion on entry
e.bind("<Motion>", lambda ev: print("motion"))
bx,by=e.winfo_rootx()+50, e.winfo_rooty()+10
u.SetCursorPos(bx,by); time.sleep(0.05)
for i in range(3): u.mouse_event(1, 1, 0, 0, None); time.sleep(0.05); r.update()
print("done motion test", flush=True)
r.destroy()
