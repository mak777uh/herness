import tkinter as tk
r=tk.Tk(); r.withdraw()
b=tk.Button(r,text="x")
print("bind class dict for .!button:", r.tk.call("bind", str(b), "<Button-1>"))
print("is class Button defined via bindclass", r.tk.call("bind", "Button", "<Button-1>"))
# Now print list of binding tables
print("all tags listed:", r.tk.call("bind", "all")[:100])
r.destroy()
