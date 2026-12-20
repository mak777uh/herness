import tkinter as tk, time
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
hits={"n":0}
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD", flush=True))); btn.place(x=20,y=56,width=64,height=30)
r.update_idletasks(); r.update()
btn.event_generate("<Enter>", x=32, y=15); btn.event_generate("<Button-1>", x=32, y=15); r.update()
print("after gen press: relief", btn.cget("relief"), "bw", r.tk.call("set","::tk::Priv(buttonWindow)"), flush=True)
btn.event_generate("<ButtonRelease-1>", x=32, y=15); r.update(); time.sleep(0.1); r.update()
print("after gen release: hits", hits["n"], flush=True)
r.destroy()
