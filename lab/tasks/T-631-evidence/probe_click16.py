import ctypes as C, tkinter as tk, time, traceback, sys
from tkinter import ttk
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV action probe"); r.geometry("520x160+100+100"); r.resizable(False,False); r.configure(bg="#f4f4f4")
def cmd():
    hits["n"]+=1
    try: print("CMD fired", hits["n"], flush=True)
    except Exception: pass
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=cmd); btn.place(x=20,y=56,width=64,height=30)
btn2=ttk.Button(r,text="Save2",command=cmd); btn2.place(x=120,y=56,width=64,height=30)
r.update_idletasks(); r.deiconify(); r.update(); time.sleep(0.2); r.update()
r.wm_attributes("-topmost", 1); r.update(); time.sleep(0.15); r.update()
for b in (btn, btn2):
    bx, by = b.winfo_rootx()+32, b.winfo_rooty()+15
    u.SetCursorPos(bx, by); time.sleep(0.1); r.update()
    u.mouse_event(0x0002, 0, 0, 0, None); time.sleep(0.08); r.update(); u.mouse_event(0x0004, 0, 0, 0, None); time.sleep(0.2); r.update()
    print("after", b, "hits", hits["n"])
# check Tk's tk::ButtonUp proc needs %W command name set by Button? Invoke via keyboard: focus and <Return>
btn.focus_set(); r.update(); btn.event_generate("<Return>"); time.sleep(0.2); r.update(); print("after Return event hits", hits["n"])
r.destroy()
