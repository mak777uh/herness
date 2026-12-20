import ctypes as C, time, tkinter as tk
u=C.windll.user32
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: print("CMD", flush=True)); btn.place(x=20,y=56,width=64,height=30)
def show(e): print("cls Button-1 tag fired", flush=True)
r.bind_class("Button", "<Button-1>", lambda e: (show(e), r.tk.call("tk::ButtonDown", "%W")), add="+")
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
r.wm_attributes("-topmost",1); r.update(); time.sleep(0.1)
bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
u.SetCursorPos(bx,by); time.sleep(0.05); r.update()
u.mouse_event(2,0,0,0,None); time.sleep(0.05); r.update()
print("during press: relief", btn.cget("relief"), "buttonWindow", r.tk.call("set","::tk::Priv(buttonWindow)"), flush=True)
u.mouse_event(4,0,0,0,None); time.sleep(0.2); r.update()
r.destroy()
