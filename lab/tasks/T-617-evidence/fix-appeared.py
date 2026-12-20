from pathlib import Path
import traceback
p=Path(r'C:\111\herness\tools\av_shell_mock_pipeline.py');s=p.read_text(encoding='utf8');p.write_text(s.replace("rect_px requires four positive ints","rect_px needs four positive ints").replace("or min(r)<=0:raise InvalidInput('rect_px needs four positive ints')","or r[0]<0 or r[1]<0 or r[2]<=0 or r[3]<=0:raise InvalidInput('rect_px needs xy >=0, wh >0')"),encoding='utf8');print('rect check consistent with nonzero x/y')
