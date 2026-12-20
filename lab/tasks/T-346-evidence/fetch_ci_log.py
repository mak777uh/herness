import subprocess,sys
from pathlib import Path
out=Path(r'C:\111\herness\lab\tasks\T-346-evidence\ci-failed.log')
p=subprocess.run(['gh','run','view','50396526423','--repo','mak777uh/herness','--log-failed'],capture_output=True,text=True,encoding='utf-8',errors='replace')
out.write_text((p.stdout or '')+(p.stderr or ''),encoding='utf-8')
print('rc',p.returncode,'bytes',out.stat().st_size)
lines=(p.stdout or '').splitlines()
for l in lines:
    if any(x in l for x in ['[FAIL]','error[','error:','Process completed','FAILED','AssertionError']):
        print(l[:700])
