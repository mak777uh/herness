import tkinter as tk, time, sys, ctypes as C
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
u=C.windll.user32
hits={"n":0}
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), print("CMD fired!", flush=True))); btn.place(x=20,y=56,width=64,height=30)
btn.bind("<ButtonPress>", lambda e: print("state", e.state, flush=True))
def go():
    r.wm_attributes("-topmost",1); r.lift(); r.update(); time.sleep(0.25); r.update()
    bx,by=btn.winfo_rootx()+32,btn.winfo_rooty()+15
    u.SetCursorPos(bx,by); time.sleep(0.05); r.update()
    u.mouse_event(2,0,0,0,None); time.sleep(0.05); r.update(); u.mouse_event(4,0,0,0,None); time.sleep(0.3); r.update()  # activation click
    # release alt keys explicitly with keybd_event
    for vk in (0x12,0xA4,0xA5): u.keybd_event(vk, 0, 2, 0)
    time.sleep(0.1); r.update()
    u.mouse_event(2,0,0,0,None); time.sleep(0.05); r.update(); u.mouse_event(4,0,0,0,None); time.sleep(0.3); r.update()
    print("hits", hits["n"], flush=True); r.after(100, r.destroy)
r.after(300, go); r.mainloop()
