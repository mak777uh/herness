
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
