from pathlib import Path
import sys
ROOT=Path(r'C:\111\herness'); sys.path.insert(0,str(ROOT))
from bin import callgraph_gate as cg
rc,out=cg.run_instrument(ROOT)
print('rc',rc); print(out[-2000:])
tmp=ROOT/cg.TMP_REL
if rc==0 and tmp.exists():
    dst=ROOT/cg.REPORT_REL
    dst.write_bytes(tmp.read_bytes())
    print('updated',dst,'bytes',dst.stat().st_size)
else:
    print('not updated')
