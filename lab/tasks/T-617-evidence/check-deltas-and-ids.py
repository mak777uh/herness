"""T-617 isolated end-to-end synthetic pipeline checks; no desktop calls."""
from pathlib import Path
import sys,copy
r=Path(r'C:\111\herness');sys.path.insert(0,str(r))
from tools import av_screen_shell_mock as m
W,H=128,64
empty=lambda:[[False]*W for _ in range(H)]
mask=empty()
for y in range(32):
    for x in range(32):mask[y][x]=True
mask2=empty()
for y in range(32):
    for x in range(32,64):mask2[y][x]=True
frames=[{'width':128,'height':64,'ts':t} for t in (0,20,40)]
shape=[{'rect_px':[0,0,64,32],'text':'Synthetic headline'},{'rect_px':[64,40,32,24],'text':'Synthetic persistent'}]
truth=[copy.deepcopy(shape),copy.deepcopy(shape),[{'rect_px':[0,0,64,32],'text':'Synthetic changed headline'},copy.deepcopy(shape[1])]]
ticks=list(m.run_shell_mock(frames,change_masks=[mask,mask2,mask],oracle_text=truth,synthetic_ocr={0:{(0,0,64,32):{'text':'Synthetic headline (stub)','conf':.94}}},tile_px=32))
for t in ticks:print(t['seq'],t['complete'],[(e['type'],e['eid'],e['text'],e['source']) for e in t['events']],t['ocr_requests'],t['oracle_fallback_requests'],t['rois'])
try:
    print('fold',m.apply_event_stream(ticks)['screen'])
except Exception as e:print(type(e).__name__,e)
