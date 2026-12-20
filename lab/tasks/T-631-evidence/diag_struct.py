import ctypes as C, sys
sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
print("MOUSEINPUT fields", [(n, getattr(a.MOUSEINPUT, n).offset, getattr(a.MOUSEINPUT, n).size) for n, t in a.MOUSEINPUT._fields_])
print("INPUT fields", a.INPUT._fields_[0], "union at", a.INPUT.u.offset)
i=a.INPUT(type=0, u=a.INPUT_UNION(mi=a.MOUSEINPUT(0,0,0,2,0,None)))
raw=bytes(i); print("bytes", raw.hex())
