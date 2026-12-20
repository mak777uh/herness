import ctypes as C, time, tkinter as tk
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.resizable(False,False); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: hits.__setitem__("n",hits["n"]+1)); btn.place(x=20,y=56,width=64,height=30)
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
r.wm_attributes("-topmost",1); r.update(); time.sleep(0.15); r.update()
print("Priv(window) before:", r.tk.call("set", "::tk::Priv(window)"))
bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
u.SetCursorPos(bx,by); time.sleep(0.1); r.update()
u.mouse_event(2,0,0,0,None); time.sleep(0.08); r.update()
print("Priv(window) during press:", r.tk.call("set", "::tk::Priv(window)"), "buttonWindow:", r.tk.call("set", "::tk::Priv(buttonWindow)"))
u.mouse_event(4,0,0,0,None); time.sleep(0.2); r.update()
print("after release hits", hits["n"], "Priv(window):", r.tk.call("set", "::tk::Priv(window)"))
print("all binding tags Button:", r.tk.call("bind", "Button"))
r.destroy()
