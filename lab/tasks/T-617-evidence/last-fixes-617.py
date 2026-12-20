"""Use consistent geometry extraction for sorted layout entries and preserve generic rectangle helper."""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_shell_mock_pipeline.py');s=p.read_text(encoding='utf8');i=s.index('def _overlap(');j=s.index('\ndef _layout(',i)
s=s[:i]+'''def _overlap(entry_or_rect,area):
    r=entry_or_rect[2] if isinstance(entry_or_rect,tuple) and len(entry_or_rect)==3 and isinstance(entry_or_rect[0],list) else entry_or_rect
    if isinstance(r,Mapping):r=r['rect_px']
    r=_r(r)
    return r[0]<area[0]+area[2] and area[0]<r[0]+r[2] and r[1]<area[1]+area[3] and area[1]<r[1]+r[3]

def _bbox(entry_or_rect,area):
    r=entry_or_rect[2] if isinstance(entry_or_rect,tuple) and len(entry_or_rect)==3 and isinstance(entry_or_rect[0],list) else entry_or_rect
    if isinstance(r,Mapping):r=r['rect_px']
    r=_r(r)
    return r[0]>=area[0] and r[1]>=area[1] and r[0]+r[2]<=area[0]+area[2] and r[1]+r[3]<=area[1]+area[3]
'''+s[j:]
p.write_text(s,encoding='utf8');print('geometry adapter narrowed to sorted layout entries')
