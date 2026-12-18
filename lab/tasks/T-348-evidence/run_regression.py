import subprocess, sys
from pathlib import Path
ROOT=Path(r'C:\111\herness'); EV=ROOT/'lab/tasks/T-348-evidence'
for f in ['tests/test_w03_lifecycle_review3.py','tests/test_repo_digest.py']:
    p=subprocess.run([sys.executable,str(ROOT/f)],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace')
    (EV/(Path(f).stem+'.log')).write_text((p.stdout or '')+(p.stderr or ''),encoding='utf-8')
    print(f,'rc=',p.returncode,((p.stdout or '')+(p.stderr or '')).strip().splitlines()[-1:])
