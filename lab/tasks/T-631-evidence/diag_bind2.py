import tkinter as tk
r=tk.Tk(); r.withdraw()
print("bind Button <Button-1>:", r.tk.call("bind", "Button", "<Button-1>"))
print("ButtonDown body:", r.tk.call("info", "body", "tk::ButtonDown")[:600])
r.destroy()
