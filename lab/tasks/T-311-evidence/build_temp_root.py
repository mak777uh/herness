import sys, subprocess
from pathlib import Path
root=Path(r'C:\111\herness-lab\tmp\T-311-root')
sys.path.insert(0,str(root/'bin'))
import build_room
def wsl_root(script):
    p=subprocess.run(['wsl','-u','root','-e','bash','-lc',script],capture_output=True,text=True,encoding='utf-8',errors='replace',cwd=str(root))
    return p.returncode,(p.stdout or '')+(p.stderr or '')
build_room.wsl=wsl_root
m=build_room.load()
print('ROOT',build_room.ROOT)
rc=build_room.build(m)
print('BUILD_RC',rc)
if rc==0:
    print('CHECK_RC',build_room.check(m))
sys.exit(rc)
