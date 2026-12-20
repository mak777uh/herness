"""Normalize all accesses of sorted oracle tuple to rect tuple in bbox comparisons."""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_shell_mock_pipeline.py');s=p.read_text(encoding='utf8')
for a,b in [('scope=[r[2] for r in truth if any(_bbox(r,area) for area in [p[\'rect_px\'] for p in rois])]','scope=[r[2] for r in truth if any(_bbox(r[2],area) for area in [p[\'rect_px\'] for p in rois])]'),('if not full and not any(_bbox(r[2],a) for a in active_rois):continue','if not full and not any(_bbox(r[2],a) for a in active_rois):continue')]:
 if a in s:s=s.replace(a,b)
p.write_text(s,encoding='utf8')
