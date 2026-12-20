import ctypes as C, subprocess, sys, time, os
# child process creates a Tk window and a watcher thread/file; parent clicks
child = r'''
import tkinter as tk, time, sys, json
r=tk.Tk(); r.title("AV diag"); r.geometry("520x160+100+100"); r.configure(bg="#f4f4f4")
hits={"n":0}
btn=tk.Button(r,text="Save",font=("Segoe UI",11),command=lambda: (hits.__setitem__("n",hits["n"]+1), open("C:/111/herness/lab/tasks/T-631-evidence/child_click.txt","w").write("CMD"))); btn.place(x=20,y=56,width=64,height=30)
r.bind_all("<ButtonPress-1>", lambda e: open("C:/111/herness/lab/tasks/T-631-evidence/child_press.txt","a").write("press\n"))
def tick():
    r.wm_attributes("-topmost",1); r.update()
    open("C:/111/herness/lab/tasks/T-631-evidence/child_geom.txt","w").write(json.dumps([btn.winfo_rootx(), btn.winfo_rooty(), btn.winfo_id()]))
    r.after(3500, lambda: (open("C:/111/herness/lab/tasks/T-631-evidence/child_hits.txt","w").write(str(hits["n"])), r.destroy()))
r.after(200, tick); r.mainloop()
'''
open(r"C:\111\herness\lab\tasks\T-631-evidence\child_tk.py","w").write(child)
p = subprocess.Popen([sys.executable, "-B", r"C:\111\herness\lab\tasks\T-631-evidence\child_tk.py"])
time.sleep(1.2)
geom = eval(open(r"C:\111\herness\lab\tasks\T-631-evidence\child_geom.txt").read())
print("geom", geom)
u=C.windll.user32
bx,by = geom[0]+32, geom[1]+15
u.SetCursorPos(bx,by); time.sleep(0.1); u.mouse_event(2,0,0,0,None); time.sleep(0.08); u.mouse_event(4,0,0,0,None)
p.wait(); print("hits", open(r"C:\111\herness\lab\tasks\T-631-evidence\child_hits.txt").read(), "press file", os.path.exists(r"C:\111\herness\lab\tasks\T-631-evidence\child_press.txt"))
