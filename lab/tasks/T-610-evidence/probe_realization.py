"""Own Tk only. Read back actual nonuniform frame pixel counts after each wait. No OCR yet, no external pixels."""
import os,sys,time,ctypes as c
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'tools'));sys.path.insert(0,str(Path(os.environ['TEMP'])/'dsh-t580-ocr'))
from av_ocr_ui_probe import copy_owned_client
from PIL import Image
import tkinter as t
r=t.Tk();r.withdraw();r.geometry('1250x500+32+32');r.resizable(False,False);r.configure(bg='#e8eef5');r.title('AV own OCR mixin');r.update_idletasks()
lab=t.Label(r,text='Export saved. Invoice 2026.',font=('Segoe UI',16,'normal'),bg='#e8eef5',fg='#122235',padx=6,pady=6).pack(anchor='w',padx=24,pady=(14,4));f=t.Frame(r);f.pack(anchor='w',padx=24,pady=(9,6));bs=[]
for s in [16,20,24]:
 b=t.Button(f,text='Save',font=('Segoe UI',s,'normal'),bg='#ffffff',fg='#122235',padx=8,pady=6,command=lambda:None);b.pack(side='left',padx=(0,28));bs.append(b)
r.deiconify();r.lift()
for i in range(25):
 r.update_idletasks();r.update();time.sleep(.04)
 im,cap=copy_owned_client(r.winfo_id(),'printwindow',Image);print(i+1,'step',im.getextrema(),len(im.getcolors(maxcolors=1250*500) or []),'rects',[(b.winfo_width(),b.winfo_height()) for b in bs],'view',r.winfo_viewable(),flush=True)
 if any(lo!=hi for lo,hi in im.getextrema()):
  im.save(Path(__file__).resolve().parent/'realization-own.png');break
else:print('NO_DIVERSE_CAPTURE_BLOCKED',flush=True)
r.destroy()
