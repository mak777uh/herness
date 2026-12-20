from pathlib import Path
p=Path(r'C:\111\herness\tools\av_shell_mock_pipeline.py');s=p.read_text(encoding='utf8');a="    r=next(iter(txt),None) if isinstance(txt,tuple) else _r(txt)\n    if r is None or type(r) is not int:raise InvalidInput('fixture bbox must supply rect tuple')\n    return r>=area[0]";assert s.count(a)==1
s=s.replace(a,"    if isinstance(txt,tuple) and len(txt)==4 and all(type(q)is int for q in txt):return _r(txt)\n    r=_r(txt)\n    return r[0]>=area[0]");p.write_text(s,encoding='utf8');print('bbox tuple check corrected')
