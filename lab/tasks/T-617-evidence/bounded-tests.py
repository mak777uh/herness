"""T-617 bounded synthetic pipeline safety checks; only callbacks supplied by tests."""
from pathlib import Path
import sys
r=Path(r'C:\111\herness');sys.path.insert(0,str(r))
from tools import av_shell_mock_pipeline as p
import copy
W,H=320,96

def mk(mask,frames):
    return [{'width':W,'height':H,'ts':t} for t in frames],[mask[:] for _ in frames]
mask=[[False]*W for _ in range(H)]
for x,y in ((0,0),(10,10),(32,32)):mask[y][x]=True
tiles=p.changed_tiles(mask,W,H);print('tile',sorted(tiles));print('roi',p.merge_rois(tiles,W,H));
frames,masks=mk(mask,[1,2]);mask2=[[False]*W for _ in range(H)];masks[1]=mask2
truth=[{'rect_px':[0,0,160,32],'text':'Synthetic A'},{'rect_px':[32,32,160,32],'text':'Synthetic B'}]
raw=list(p.pipeline(frames,change_masks=masks,ocr_stub=[{},{}],oracle_text=[truth,copy.deepcopy(truth)],tile_px=32));print([(t['initial_snapshot'],t['complete'],t['oracle_fallback_requests'],[(e['type'],e['eid'],e['text']) for e in t['events']],len(t['rois'])) for t in raw]);
