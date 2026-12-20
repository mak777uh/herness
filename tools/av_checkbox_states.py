"""T-655 check ON/OFF own test Checkbutton state via indicator interior color; compare Tesseract leading glyph separately.
Only self-created own Tk via recorded native PrintWindow. Frames are actual different toggle states, same text.
"""
from __future__ import annotations
import argparse,hashlib,json,subprocess,time,traceback
from pathlib import Path
from PIL import Image
import tkinter as tk
import av_ocr_ui_probe as own


def main(E):
 E=Path(E);E.mkdir(parents=True,exist_ok=True);TESS=Path(__import__('os').environ['LOCALAPPDATA'])/'Temp/dsh-t592-ocr/portable/tesseract.exe';r=None;rows=[];err=[]
 try:
  r=tk.Tk();r.withdraw();r.title('T655 own checkbox state fixture');r.geometry('400x140+80+80');r.resizable(False,False);r.configure(bg='#f4f4f4');var=tk.BooleanVar(r,value=False);label=tk.Checkbutton(r,text='Auto-export',font=('Segoe UI',11),fg='#101010',bg='#f4f4f4',selectcolor='#ffffff',activebackground='#f4f4f4',variable=var);label.place(x=20,y=24);r.deiconify();r.lift();r.update_idletasks();r.update()
  def pump(n=4):
   for _ in range(n):r.update_idletasks();r.update();time.sleep(.034)
  pump(7)
  def sample(tag):
   pump(4);pic,meta=own.copy_owned_client(r.winfo_id(),'printwindow',Image);assert pic is not None and meta.get('returned'),meta
   # Only entire own window (not full desktop) format RGB PrintWindow pixels, local crop authorized for small ON/OFF evidence.
   f=pic.convert('RGB');assert f.size==(400,140);full=E/f'{tag}-own-window-printwindow.png';f.save(full);c=f.crop((20,24,160,60));raw=E/f'{tag}-caption-baseline.png';c.save(raw);ind=f.crop((0,0,18,24));ig=ind.convert('L');gr=E/f'{tag}-indicator-gray.png';ig.save(gr);Y=list(ig.getdata());n=len(Y);bright=sum(v>=245 for v in Y);dark=sum(v<130 for v in Y);v=var.get();image_stats={'n_pixels':n,'interior_mean_luma':sum(Y)/n,'interior_fraction_bright_ge245':bright/n,'interior_fraction_dark_lt130':dark/n};row={'tag':tag,'known_toggle_value_ON':v,'actual_model_state':'ON'if v else 'OFF','native_bool':bool(v),'frame_sha256':hashlib.sha256(full.read_bytes()).hexdigest(),'PrintWindow': {k:meta.get(k)for k in ('returned','hwnd','width','height')},'indicator_box_relative_xyxy':[0,0,18,24],'interior_rgb':image_stats,'prefix_ocr':[]}
   for psm in (6,7,11):
    a=time.perf_counter_ns();p=subprocess.run([str(TESS),str(raw),'stdout','-l','eng','--oem','3','--psm',str(psm),'--dpi','96'],capture_output=True,encoding='utf8',errors='replace',timeout=8);ms=(time.perf_counter_ns()-a)/1e6;t=p.stdout.strip();row['prefix_ocr'].append({'psm':psm,'raw':t,'normalized':' '.join(t.split()).lower(),'lead_tokens':t.split()[:1],'seconds_cpu_invocation_ms':ms,'rc':p.returncode})
   rows.append(row);print(tag,'ON'if v else 'OFF',image_stats,[(q['psm'],q['raw'])for q in row['prefix_ocr']],flush=True);return c
  initial=sample('bootstrap-off');initial.crop((0,0,18,24)).resize((36,48),Image.Resampling.BICUBIC).save(E/'bootstrap-off-indicator-up2.png')
  for j in range(5):
   var.set(True);sample(f'cycle{j+1}-ON');var.set(False);sample(f'cycle{j+1}-OFF')
  return 0
 except Exception:
  err.append(traceback.format_exc()[-1800:]);return 2
 finally:
  if r is not None:
   try:r.destroy()
   except Exception:pass
  (E/'state-observations.json').write_text(json.dumps({'schema':'herness.checkbox.states.r0','scope':'Own single real Tk Checkbutton, five ON/OFF transitions through actual BooleanVar. Reading indicator color/luminance vs full caption including glyph T/F/IT. Native PrintWindow only, manual per-state captures; OCR not gate for state classification assert. No unrelated windows/resources.','initial_bootstrap_OFF_included_stats':False,'samples':[q for q in rows if 'bootstrap' not in q['tag']],'bootstrap':[q for q in rows if 'bootstrap'in q['tag']],'errors':err},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);raise SystemExit(main(p.parse_args().output))
