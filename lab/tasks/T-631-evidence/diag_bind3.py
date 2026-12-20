import tkinter as tk
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: print("CMD", flush=True)); btn.place(x=20,y=56,width=64,height=30)
r.update(); 
try:
    r.tk.call("tk::ButtonDown", str(btn)); print("called ButtonDown ok; buttonWindow:", r.tk.call("set","::tk::Priv(buttonWindow)"))
    r.update()
    r.tk.call("tk::ButtonUp", str(btn)); print("called ButtonUp ok"); r.update()
except Exception as e:
    print("Tcl error:", repr(e)[:300])
r.destroy()
