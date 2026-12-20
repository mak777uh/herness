"""Diagnose only own Tk PrintWindow return/pixels in separate disposable process (no external apps)."""
import ctypes as C
from ctypes import wintypes as W
import time,ctypes

def diag():
 import tkinter as t
 from pathlib import Path
 import sys
 sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'tools'))
 from av_ocr_ui_probe import copy_owned_client
 sys.path.insert(0, str(Path(__file__).resolve().parents[3]/'lab/tasks/T-580-evidence')); 
 import PIL
 sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'tools'))
 sys.path.append(str(Path(os.environ['TEMP'])/'dsh-t580-ocr'))
 from PIL import Image
 root=t.Tk();root.withdraw();root.geometry('1250x500+32+32');root.resizable(False,False)
 label=t.Label(root,text='Export saved. Invoice 2026.',font=('Segoe UI',16,'normal'),padx=6,pady=6);label.pack(anchor='w',padx=24,pady=(14,4));row=t.Frame(root);row.pack(anchor='w',padx=24,pady=(9,6));buttons=[]
 for s in [16,20,24]:
  b=t.Button(row,text='Save',font=('Segoe UI',s,'normal'),command=lambda:None);b.pack(side='left',padx=(0,28));buttons.append(b)
 root.update_idletasks();root.configure(bg='#e8eef5');root.deiconify();root.lift()
 for _ in range(10):root.update_idletasks();root.update();time.sleep(.03)
 print('VIEW',root.winfo_id(),root.winfo_rootx(),root.winfo_rooty(),root.winfo_width(),root.winfo_height(),[b.winfo_x() for b in buttons],flush=True)
 for method in ['printwindow','bitblt']:
  im,cap=copy_owned_client(root.winfo_id(),method,Image);print(method,im.size if im else None,im.getextrema() if im else None,cap,flush=True)
  if im is not None:im.save(str(Path(__file__).resolve().parent/f'diagnostic-{method}.png'))
 root.destroy()
import os
if __name__=='__main__':diag()
