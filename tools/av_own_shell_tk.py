"""T-614 read-only own synthetic Tk source frames for app-agnostic pixel delta probe, no OCR or foreign windows/input."""
import json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from av_ocr_ui_probe import copy_owned_client,sha
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
# Caller sets PYTHONPATH to isolated pillow; no other app capture/input.
from PIL import Image
import tkinter as t
root=t.Tk();root.withdraw();root.title('AV shell OWN Tk');root.geometry('680x220+32+32');root.resizable(False,False);root.configure(bg='#e8eff7')
label=t.Label(root,text='Export saved. Invoice 2026.',font=('Segoe UI',20,'bold'),fg='#12243a',bg='#e8eff7',padx=9,pady=8);label.pack(anchor='w',padx=20,pady=(4,4));button=t.Button(root,text='Saved',font=('Segoe UI',20,'bold'),fg='#12243a',bg='#ffffff',activebackground='#cbd9ea',activeforeground='#12243a',padx=8,pady=6,relief='solid',bd=1,highlightthickness=1,command=lambda:None);button.pack(anchor='w',padx=24,pady=(0,4))
root.update_idletasks();root.deiconify();root.lift()
for _ in range(5):root.update_idletasks();root.update();time.sleep(.02)
rows=[];previous=None;w,h=680,220
for i in range(8):
    mutate=''
    if i==1:label.configure(text='Export saved. Invoice 2027.');mutate='label_2027'
    if i==3:button.configure(text='Save');mutate='button_Save'
    if i==6:label.configure(text='Export saved. Invoice 2026.');button.configure(text='Saved');mutate='return_changed'
    if mutate:
        prepared=time.perf_counter_ns()
        for _ in range(4):root.update_idletasks();root.update();time.sleep(.018)
        ready=prepared/1e6
    pic,cap=copy_owned_client(root.winfo_id(),'printwindow',Image);assert pic is not None and cap.get('returned') and not cap.get('error');pic=pic.convert('RGB');assert pic.size==(w,h) and any(a!=b for a,b in pic.getextrema());cur=pic.tobytes();p=out/f'view-{i:02d}.png';pic.save(p,'PNG');row={'kind':'OWN_TK_CAPTURE','frame':i,'width':w,'height':h,'rgb_path':p.name,'sha256':sha(p),'observed_caption':str(label.cget('text')),'observed_button':str(button.cget('text')),'mutation':mutate,'capture':cap};rows.append(row)
    if previous is not None:rows.append({'kind':'OWN_TK_PIXEL_CHANGE','from_frame':i-1,'to_frame':i,'from_rgb_path':f'view-{i-1:02d}.png','to_rgb_path':p.name,'available_ms':ready})
    previous=cur
root.destroy();(out/'bindings.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
