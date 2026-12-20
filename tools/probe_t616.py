"""Local evidence of actual validation behavior against raw byte arrays. No patch, GUI or OCR."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent));import av_shell_capture as s
cases=[(bytes([0,18,52]),bytes([0,18,52]),1,1,1),(bytes([0,18,52]),bytes([0,18,52]),1,1,0),(bytes([0,18,52]),bytes([0,18]),1,1,2),(bytes([0,18,52]),b'',1,1,1),(bytes([0,18,52,86]),bytes([0,18,52,86]),1,1,2)]
for a,b,w,h,t in cases:
 try:print('ACCEPT',len(a),len(b),w,h,t,s.tile_diff(a,b,w,h,t))
 except ValueError as e:print('REJECT',len(a),len(b),w,h,t,str(e)[:125])
print('crop extra',s.crop_ocr_tiles(bytes([0,18,52,86]),bytes([0,18,52,86]),1,1,1,lambda r,t:{'ms':0,'text':'x'}))
print('crop zero width',s.crop_ocr_tiles(b'',b'',0,1,1,lambda r,t:{'ms':0,'text':'x'},False))
