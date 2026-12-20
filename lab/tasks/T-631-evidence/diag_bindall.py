import tkinter as tk
r=tk.Tk(); r.withdraw()
b=tk.Button(r,text="x")
print("bindtags", b.bindtags())
print("all binds on .!button:", r.tk.call("bind", str(b)))
print("class Button:", r.tk.call("bind","Button")[:300])
r.destroy()
