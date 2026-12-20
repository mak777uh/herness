import tkinter as tk
print([ (k,v) for k,v in vars(tk).items() if k.startswith('Button') or k in ('Shift','Control','Lock','Mod1')][:10])
r=tk.Tk(); r.withdraw(); print(r.tk.call("info","patchlevel")); r.destroy()
