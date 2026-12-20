import ctypes as C, tkinter as tk, time
u=C.windll.user32
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
hits={"n":0}
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
for msgname, wparam, lparam in (("move",0,0),("lbuttondown",0x0001,0x00020008),("lbuttonup",0,0x00020008)):
    if msgname=="move":
        u.mouse_event(1, 1, 1, 0, None)   # MOUSEEVENTF_MOVE
    elif msgname=="lbuttondown":
        u.mouse_event(2, 0, 0, 0, None)
    else:
        u.mouse_event(4, 0, 0, 0, None)
    time.sleep(0.1); r.update(); print(msgname, "hits", hits["n"], "relief", btn.cget("relief"), flush=True)
r.destroy()
