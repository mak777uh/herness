import tkinter as tk
r=tk.Tk(); r.withdraw()
print(r.bind_class("Button","<ButtonRelease-1>"))
print(r.bind_class("Button","<ButtonPress-1>"))
r.destroy()
