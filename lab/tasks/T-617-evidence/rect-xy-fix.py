from pathlib import Path
p=Path(r'C:\111\herness\tools\av_screen_shell_mock.py');s=p.read_text(encoding='utf8');a="or min(r)<=0:raise InvalidInput('rect_px requires four positive ints')";assert s.count(a)==1;s=s.replace(a,"or r[0]<0 or r[1]<0 or r[2]<=0 or r[3]<=0:raise InvalidInput('rect_px requires nonnegative origin, positive sizes')");p.write_text(s,encoding='utf8')
