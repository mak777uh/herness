"""T-617 exact line edits: overlapping oracle regions share ROI and valid IDs."""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_shell_mock_pipeline.py');lines=p.read_text(encoding='utf8').splitlines()
replacements={122:"            if not full and not any(_overlap(r[2],a) for a in active_rois):continue",132:"            eid=prior_by_rect.get(rect) if not full else eids[key]",150:"                if any(_overlap(tuple(old['rect_px']),a) for a in active_rois) and any(_bbox(tuple(old['rect_px']),a) for a in active_rois):continue",159:"                if eid not in current and any(_overlap(tuple(v['rect_px']),a) for a in active_rois) and any(_bbox(tuple(v['rect_px']),a) for a in active_rois):events.append({'type':'gone',**copy.deepcopy(v)})"}
for i,val in replacements.items():lines[i-1]=val
s='\n'.join(lines)+'\n'
a='def _bbox(txt,area):';assert s.count(a)==1;s=s.replace(a,'def _overlap(txt,area):\n    r=_r(txt)\n    return r[0]<area[0]+area[2] and area[0]<r[0]+r[2] and r[1]<area[1]+area[3] and area[1]<r[1]+r[3]\n\n'+a)
p.write_text(s,encoding='utf8')
# Fix test-demo's duplicate mask issue: preserve frames and set one tile for stub value. Use raw CLI
# with coherent 3 frames where tick0 detects sentence (same underlying text), tick2 changes visible text.
p=Path(r'C:\111\herness\tools\av_screen_shell_mock.py');s=p.read_text(encoding='utf8');marker="    rows=list(run_shell_mock(frames,change_masks=masks,oracle_text=truth,synthetic_ocr={1:{(0,0,64,32):{'text':'Synthetic first line (stub)','conf':.93}}}))";assert s.count(marker)==1
s=s.replace(marker,"    masks[2]=[[False]*w for _ in range(h)]\n    for y in range(0,32):\n        for x in range(32,64):masks[1][y][x]=True\n    truth[1][0]['text']='Synthetic first line stub'\n    truth[2]=[{'rect_px':[0,0,64,32],'text':'Synthetic first line revised'},{'rect_px':[64,32,48,24],'text':'Synthetic old status'}]\n    rows=list(run_shell_mock(frames,change_masks=masks,oracle_text=truth,synthetic_ocr={1:{(0,0,64,32):{'text':'Synthetic first line stub','conf':.93}}},tile_px=32))")
p.write_text(s,encoding='utf8');print('region overlap and demo update applied')
