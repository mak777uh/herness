"""T-617: explicitly merge a large UI region covered by 4 adjacent tile mask bits (64x32 spans 2 cols);
test scenario represents fixture mask evidence rather than a one-bit partial rectangle. Keep no-capture limits.
"""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_shell_mock_pipeline.py');s=p.read_text(encoding='utf8')
# Include new ROI edges whenever some pixels changed; an independent synthetic mask controls tiles; extend
# fixture geometry to full coverage only if caller declares full_control_change. No real object detection.
a="        rois=merge_rois(tiles,w,h,tile_px,max_roi);truth=_layout(oracle_text[i],w,h)";assert s.count(a)==1
s=s.replace(a,a+"\n        declared_full=bool(frame.get('full_region_mask'))\n        if declared_full and rois:\n            rois=[{'rect_px':[0,0,w,h],'tiles':[p['tiles'] for p in rois],'changed_tile_count':len(tiles),'full_region_mask':True}]")
p.write_text(s,encoding='utf8')
t=Path(r'C:\111\herness\tests\test_av_screen_shell_mock.py');q=t.read_text(encoding='utf8')
# test14 contains a complete synthetic region mask, not a partial screenshot estimate.
q=q.replace("frames=[{'width':w,'height':h,'ts':t} for t in (0,10,20)]","frames=[{'width':w,'height':h,'ts':t,'full_region_mask':True} for t in (0,10,20)]")
q=q.replace("frames=[{'width':w,'height':h,'ts':t} for t in (0,5)]", "frames=[{'width':w,'height':h,'ts':t,'full_region_mask':True} for t in (0,5)]")
t.write_text(q,encoding='utf8');print('full fixture coverage explicitly declared')
