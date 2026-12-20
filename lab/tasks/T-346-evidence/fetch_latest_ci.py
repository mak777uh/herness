import subprocess,sys
from pathlib import Path
run=sys.argv[1] if len(sys.argv)>1 else '50397840579'
out=Path(r'C:\111\herness\lab\tasks\T-346-evidence')/f'ci-{run}.log'
p=subprocess.run(['gh','run','view',run,'--repo','mak777uh/herness','--log-failed'],capture_output=True,text=True,encoding='utf-8',errors='replace')
out.write_text((p.stdout or '')+(p.stderr or ''),encoding='utf-8')
print('rc',p.returncode,'bytes',out.stat().st_size)
seen=set()
for l in (p.stdout or '').splitlines():
    if any(x in l for x in ['[FAIL]','error[','error:','Process completed','FAILED']):
        key=l.split(' ',2)[-1][:180]
        if key not in seen:
            seen.add(key); print(l[:600])
