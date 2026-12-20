import ctypes as C, tkinter as tk, time, sys
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
hits={"n":0}
r=tk.Tk(); r.title("AV action probe"); r.geometry("520x160+100+100"); r.resizable(False,False); r.configure(bg="#f4f4f4")
lbl=tk.Label(r,text="Export saved. Invoice 2026.",bg="#f4f4f4",fg="#101010",font=("Segoe UI",11)); lbl.place(x=20,y=20)
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), lbl.configure(text="Export saved. Invoice 2027."))); btn.place(x=20,y=56,width=64,height=30)
btn.bind("<ButtonPress-1>", lambda e: print(" ButtonPress-1 at", e.x, e.y, e.num))
btn.bind("<ButtonRelease-1>", lambda e: print(" ButtonRelease-1 at", e.x, e.y))
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
r.wm_attributes("-topmost", 1); r.update(); time.sleep(0.15); r.update()
bx, by = btn.winfo_rootx()+32, btn.winfo_rooty()+15
print("coords", bx, by, "btn hwnd", btn.winfo_id())
d=a.dispatch_click(bx, by)
for i in range(20): r.update(); time.sleep(0.05)
print("hits", hits["n"], "text", lbl.cget("text"))
print("invoke() directly:", btn.invoke()); r.update(); print("hits after invoke", hits["n"], "text", lbl.cget("text"))
r.destroy()
