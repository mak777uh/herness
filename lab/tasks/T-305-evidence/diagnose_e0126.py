import sys, re
from pathlib import Path
R=Path(r'C:\111\herness')
sys.path.insert(0,str(R))
from tests import test_claims_replay as t
for args,label in [("test --release --lib -- --test-threads=1","lib"),("test --release --tests -- --test-threads=1","tests")]:
    rc,out=t.run_cargo(R,args)
    ev=Path(r'C:\111\herness\lab\tasks\T-305-evidence')
    (ev/f'e0126-{label}.log').write_text(out,encoding='utf-8')
    print('LABEL',label,'rc',rc,'failures',t.failures_of(out))
    for line in out.splitlines():
        if 'FAILED' in line or 'test result:' in line or 'panicked at' in line or 'assertion' in line:
            print(line[:500])
