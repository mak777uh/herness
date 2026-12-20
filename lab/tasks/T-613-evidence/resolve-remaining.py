"""T-613 narrow own implementation patch: remove malformed redundant assertion; fix fake input cycle."""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_screen_shell_mock.py');s=p.read_text(encoding='utf8')
line="    if state.get('elements')!={**content,**{k:v for k,v in e.items() if k not in FIELDS} for k,e in state['elements'].items()}:raise InvalidInput('check input complete')\n"
assert s.count(line)==1
s=s.replace(line,'')
p.write_text(s,encoding='utf8')
print('removed redundant invalid state expression')
