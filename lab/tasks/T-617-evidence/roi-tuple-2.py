from pathlib import Path
p=Path(r'C:\111\herness\tools\av_shell_mock_pipeline.py');s=p.read_text(encoding='utf8');i=s.index('def _bbox(');j=s.index('\ndef _layout(',i);s=s[:i]+'''def _bbox(txt,area):
    r=_r(txt) # internal truth entries are normalized to (x,y,w,h) tuples
    return r[0]>=area[0] and r[1]>=area[1] and r[0]+r[2]<=area[0]+area[2] and r[1]+r[3]<=area[1]+area[3]
'''+s[j:]
a="    if not full and not any(_bbox(r,a) for a in active_rois):continue";assert s.count(a)==1;s=s.replace(a,"    if not full and not any(_bbox(r[2],a) for a in active_rois):continue")
p.write_text(s,encoding='utf8')
