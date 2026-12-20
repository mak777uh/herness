import ctypes as C, tkinter as tk, time
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV action probe"); r.geometry("520x160+100+100"); r.resizable(False,False); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1))); btn.place(x=20,y=56,width=64,height=30)
btn.bind("<ButtonPress-1>", lambda e: print(" press: btn state", btn.cget("state"), "relief", btn.cget("relief")), add="+")
btn.bind("<ButtonRelease-1>", lambda e: print(" release: btn state", btn.cget("state"), "relief", btn.cget("relief")), add="+")
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
r.wm_attributes("-topmost", 1); r.update(); time.sleep(0.15); r.update()
bx, by = btn.winfo_rootx()+32, btn.winfo_rooty()+15
u.SetCursorPos(bx, by); time.sleep(0.1); r.update()
u.mouse_event(0x0002, 0, 0, 0, None); time.sleep(0.05); r.update(); print("mid hits", hits["n"]); time.sleep(0.05)
u.mouse_event(0x0004, 0, 0, 0, None); time.sleep(0.2); r.update(); print("hits", hits["n"])
print("direct invoke test"); print(btn.invoke(), hits["n"])
r.destroy()
