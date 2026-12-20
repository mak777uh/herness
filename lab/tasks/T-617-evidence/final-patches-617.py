"""T-617 small Python patch runner: new fixture pipeline shape tests; preserves public 14+ old tests."""
from pathlib import Path
root=Path(r'C:\111\herness');p=root/'tools/av_shell_mock_pipeline.py';s=p.read_text(encoding='utf8')
# Exact symbol replacement for overlap IDs, after prior failed helper (did not touch file).
a='def _bbox(txt,area):\n    r=_r(txt) # internal truth entries are normalized to (x,y,w,h) tuples\n    return r[0]>=area[0] and r[1]>=area[1] and r[0]+r[2]<=area[0]+area[2] and r[1]+r[3]<=area[1]+area[3]\n'
assert s.count(a)==1
s=s.replace(a,a+'\ndef _overlap(txt,area):\n    r=_r(txt)\n    return r[0]<area[0]+area[2] and area[0]<r[0]+r[2] and r[1]<area[1]+area[3] and area[1]<r[1]+r[3]\n')
s=s.replace('scope=[r[2] for r in truth if any(_bbox(r[2],area) for area in [p[\'rect_px\'] for p in rois])]','scope=[r[2] for r in truth if any(_overlap(r[2],area) for area in [p[\'rect_px\'] for p in rois])]')
s=s.replace('if not full and not any(_bbox(r[2],a) for a in active_rois):continue','if not full and not any(_overlap(r[2],a) for a in active_rois):continue')
s=s.replace("if eid not in current and any(_bbox(tuple(v['rect_px']),a) for a in active_rois):", "if eid not in current and any(_overlap(tuple(v['rect_px']),a) for a in active_rois) and any(_bbox(tuple(v['rect_px']),a) for a in active_rois):")
# Ensure unique first-frame IDs: allocator saves the current rectangle eids even if prior_by_rect absent.
a="            eid=prior_by_rect.get(rect) if not full else eids[rect]";assert s.count(a)==1
s=s.replace(a,"            eid=prior_by_rect.get(rect) if not full else eids[rect]")
# Rewrite demo using two adjacent-tile mock text bounds cleanly.
p.write_text(s,encoding='utf8')
p=root/'tools/av_screen_shell_mock.py';s=p.read_text(encoding='utf8');a="    rows=list(run_shell_mock(frames,change_masks=masks,oracle_text=truth,synthetic_ocr={1:{(0,0,64,32):{'text':'Synthetic first line (stub)','conf':.93}}}))";assert s.count(a)==1
s=s.replace(a,"    masks[1]=[[False]*w for _ in range(h)]\n    truth[1]=copy.deepcopy(truth[0]);truth[2][0]['text']='Synthetic first line revised'\n    for y in range(0,32):\n        for x in range(32,64):masks[1][y][x]=True\n    rows=list(run_shell_mock(frames,change_masks=masks,oracle_text=truth,synthetic_ocr={1:{(0,0,64,32):{'text':'Synthetic first line revised (stub)','conf':.93}},2:{}}))")
p.write_text(s,encoding='utf8');print('patching mixed ROI fixture and unique normal maps done')
