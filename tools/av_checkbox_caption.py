"""T-655 own T652 captures: caption true pixel clipping after checkbox indicator; native Tesseract psm6/7/11 rgb/gray/up2.
No Tk / screen capture here. Records post-hoc suffix normalization separately from literal OCR.
"""
from __future__ import annotations
import ast,json,hashlib,subprocess,time,sys
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];OLD=ROOT/'lab/tasks/T-652-evidence/run/crops';TESS=Path(__import__('os').environ.get('LOCALAPPDATA',''))/'Temp/dsh-t592-ocr/portable/tesseract.exe';LABEL='Auto-export';OFFSETS=(0,16,18,20,22,24);MODES=('rgb','gray','up2');PSMS=(6,7,11)


def normalized(s):return ' '.join(str(s).split()).lower()


def suffix(raw):
 tok=normalized(raw).split();lead=bool(tok and tok[0] in ('t','f','it'));return {'normalized':normalized(raw),'leading_token':tok[0] if lead and tok else None,'prefix_glyph_removed':lead,'suffix_exact':(' '.join(tok[1:] if lead else tok)==normalized(LABEL)),'literal_exact':normalized(raw)==normalized(LABEL)}


def measure(E):
 E=Path(E);E.mkdir(parents=True,exist_ok=True);D=E/'clips';D.mkdir(exist_ok=True);out=[]
 for i in range(5):
  f=OLD/f'f{i}_check_rgb.png';assert f.is_file();b=f.read_bytes();orig=Image.open(f).convert('RGB');assert orig.size==(130,24);base=subprocess.run([str(TESS),str(f),'stdout','-l','eng','--oem','3','--psm','6','--dpi','96'],capture_output=True,encoding='utf8',errors='replace',timeout=8);print('BASE',i,repr(base.stdout.strip()),flush=True);out.append({'i':i,'offset':0,'mode':'original','psm':6,'raw':base.stdout.strip(),'rc':base.returncode,'ms':None,'sha':hashlib.sha256(b).hexdigest(),**suffix(base.stdout.strip())});# original reported no UI, no saving new
  for off in OFFSETS:
   for mode in MODES:
    crop=orig.crop((off,0,130,24));rgb=crop;gray=rgb.convert('L');tested={'rgb':rgb,'gray':gray,'up2':gray.resize((gray.width*2,gray.height*2),Image.Resampling.BICUBIC)}[mode];dest=D/f'f{i}-{off}-{mode}.png';tested.save(dest)
    for psm in PSMS:
     a=time.perf_counter_ns();p=subprocess.run([str(TESS),str(dest),'stdout','-l','eng','--oem','3','--psm',str(psm),'--dpi','96'],capture_output=True,encoding='utf8',errors='replace',timeout=8);ms=(time.perf_counter_ns()-a)/1e6;raw=p.stdout.strip();rec={'frame':i,'offset':off,'mode':mode,'psm':psm,'raw':raw,'normalized':normalized(raw),'rc':p.returncode,'ms':ms,'input_size':list(tested.size),'stderr_tail':p.stderr[-160:] if p.returncode else '', 'script':str(Path(__file__).resolve().relative_to(ROOT)),'relative_to_frame':[off,0,130,24],**suffix(raw)};out.append(rec);print('R',i,off,mode,psm,repr(raw),rec['literal_exact'],rec['suffix_exact'],round(ms,1),flush=True)
 (E/'native-caption.json').write_text(json.dumps({'schema':'herness.checkbox.clip.r0','scope':'Own T652 Checkbutton captures original130x24 rel[20,100] in560x220 own window. Crop x relative original0/16/18/20/22/24, various transforms native CLI OCR; literal and suffix returned separately. Only outputs of own known strings, no GUI action, no image persistence outside own crops.','expected':LABEL,'samples':out},ensure_ascii=False,indent=2)+'\n',encoding='utf8');return out

if __name__=='__main__':measure(Path(sys.argv[1]))
