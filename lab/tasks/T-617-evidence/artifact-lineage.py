"""Make the CLI sample's first stub/then change sequence match tests: initial OCR stub, then fallback."""
from pathlib import Path
p=Path(r'C:\111\herness\tools\av_screen_shell_mock.py');s=p.read_text(encoding='utf8');a="synthetic_ocr={1:{(0,0,64,32):{'text':'Synthetic first line stub','conf':.93}}},tile_px=32";assert s.count(a)==1;s=s.replace(a,"synthetic_ocr={0:{(0,0,64,32):{'text':'Synthetic first line','conf':.93}},1:{(0,0,64,32):{'text':'Synthetic first line stub','conf':.93}}},tile_px=32");p.write_text(s,encoding='utf8');print('CLI stub applied at initial frame and changed-stub test')
