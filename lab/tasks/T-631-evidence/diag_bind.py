import tkinter as tk
r=tk.Tk(); r.withdraw()
print("ButtonUp:", r.tk.call("info", "body", "tk::ButtonUp"))
print("---")
print("ButtonDown:", r.tk.call("info", "body", "tk::ButtonDown"))
r.destroy()
