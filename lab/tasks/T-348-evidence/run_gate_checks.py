import subprocess, sys
from pathlib import Path
ROOT=Path(r'C:\111\herness'); EV=ROOT/'lab/tasks/T-348-evidence'
for c in ['C-0141','C-0142']:
    p=subprocess.run([sys.executable, str(ROOT/'bin/check_artifacts.py'), c], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    (EV/f'check-{c}.log').write_text((p.stdout or '')+(p.stderr or ''), encoding='utf-8')
    print(c, 'rc=', p.returncode, ((p.stdout or '')+(p.stderr or '')).strip().splitlines()[-1:] )
