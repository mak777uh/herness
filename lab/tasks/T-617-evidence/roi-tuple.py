"""T-617 type-normalise fixture layout tuple -> mapping for ROI scope test."""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_shell_mock_pipeline.py');s=p.read_text(encoding='utf8');a="    if isinstance(txt,tuple) and len(txt)==4 and all(type(q)is int for q in txt):return _r(txt)\n    r=_r(txt)\n    return r[0]>=area[0]";assert s.count(a)==1
s=s.replace(a,"    if isinstance(txt,tuple) and len(txt)==4 and all(type(q)is int for q in txt):\n        r=_r(txt)\n    else:r=_r(txt['rect_px'])\n    return r[0]>=area[0]");p.write_text(s,encoding='utf8');print('bbox tuple unpack corrected')
