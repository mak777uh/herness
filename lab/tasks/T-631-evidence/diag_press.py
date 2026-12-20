import ctypes as C, time, tkinter as tk
u=C.windll.user32
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: print("CMD fired", flush=True)); btn.place(x=20,y=56,width=64,height=30)
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
r.wm_attributes("-topmost",1); r.update(); time.sleep(0.1)
bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
u.SetCursorPos(bx,by); time.sleep(0.05); r.update()
# inspect after pressing: what did Tk do? print relief and state during press
u.mouse_event(2,0,0,0,None); time.sleep(0.05); r.update()
print("during press: relief", btn.cget("relief"), "state", btn.cget("state"), "buttonWindow", r.tk.call("set","::tk::Priv(buttonWindow)"), "window", r.tk.call("set","::tk::Priv(window)"), flush=True)
u.mouse_event(4,0,0,0,None); time.sleep(0.2); r.update()
print("after release: relief", btn.cget("relief"), "state", btn.cget("state"), flush=True)
r.destroy()
