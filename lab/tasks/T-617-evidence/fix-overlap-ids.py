"""T-617 finish two core mapping fixes: current matching rectangle and overlap-aware ROIs."""
from pathlib import Path
r=Path(r'C:\111\herness');p=r'tools/av_shell_mock_pipeline.py';s=p.read_text(encoding='utf8')
a="def _bbox(txt,area):\n    r=_r(txt) # internal truth entries are normalized to (x,y,w,h) tuples\n    return r[0]>=area[0] and r[1]>=area[1] and r[0]+r[2]<=area[0]+area[2] and r[1]+r[3]<=area[1]+area[3]\n";assert s.count(a)==1
s=s.replace(a,a+"\ndef _overlap(txt,area):\n    r=_r(txt)\n    return r[0]<area[0]+area[2] and area[0]<r[0]+r[2] and r[1]<area[1]+area[3] and area[1]<r[1]+r[3]\n")
a="scope=[r[2] for r in truth if any(_bbox(r[2],area) for area in [p['rect_px'] for p in rois])]";assert s.count(a)==1
s=s.replace(a,"scope=[r[2] for r in truth if any(_overlap(r[2],area) for area in [p['rect_px'] for p in rois])]")
a="if not full and not any(_bbox(r[2],a) for a in active_rois):continue";assert s.count(a)==1
s=s.replace(a,"if not full and not any(_overlap(r[2],a) for a in active_rois):continue")
a="key=rect\n            stub=stubs.get(key)";assert s.count(a)==1;s=s.replace(a,"key=rect\n            stub=None;old_eid=prior_by_rect.get(rect)\n            if not full and old_eid and state[old_eid]['text']!=r[1]:\n                serial+=1;rect=(rect[0],rect[121]) if False else rect\n            if full and rect not in eids:eids[rect]=old_eid or f'simroi_{serial:04d}'\n            stub=stubs.get(key)")
a="eid=prior_by_rect.get(rect) if not full else eids[key]";assert s.count(a)==1;s=s.replace(a,"eid=prior_by_rect.get(rect) if not full else eids[rect]")
# Missing OCR unknown never remove. Keep GONE for confirmed entirely-contained old region absent in truth.
a="if eid not in current and any(_bbox(tuple(v['rect_px']),a) for a in active_rois):";assert s.count(a)==1;s=s.replace(a,"if eid not in current and any(_overlap(tuple(v['rect_px']),a) for a in active_rois) and any(_bbox(tuple(v['rect_px']),a) for a in active_rois):")
p.write_text(s,encoding='utf8');print('overlap and fresh identity alignment addressed')
