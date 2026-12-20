"""T-601 own-process disposable Tk fixture only for read-only .NET UIA test. No external windows, input or state actions."""
from tkinter import Tk,Label,Button
import json,os,sys
r=Tk();r.withdraw();r.title('AV UIA diagnostic own window');r.geometry('520x150+32+32');r.resizable(False,False)
Label(r,text='Export saved. Invoice 2026.',font=('Segoe UI',16)).pack(padx=16,pady=10)
Button(r,text='Save',command=lambda:None).pack()
r.update_idletasks();r.deiconify();r.lift();r.update();r.update_idletasks();r.update()
print(json.dumps({'pid':os.getpid(),'hwnd':r.winfo_id(),'title':r.title(),'size':[r.winfo_width(),r.winfo_height()]}),flush=True)
try:r.after(14000,r.quit);r.mainloop()
finally:r.destroy()
