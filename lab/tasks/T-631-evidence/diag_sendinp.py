import ctypes as C
u=C.windll.user32; k=C.windll.kernel32
print("INPUT size expected 40. last error:", )
# Reuse tools struct
import sys; sys.path.insert(0, r"C:\111\herness")
from tools import av_shell_action as a
u.SendInput.argtypes=[C.c_uint32, C.POINTER(a.INPUT), C.c_int]; u.SendInput.restype=C.c_uint32
k.SetLastError(0)
i=a.INPUT(type=0, u=a.INPUT_UNION(mi=a.MOUSEINPUT(100,100,0,1,0,None)))
n=u.SendInput(1, C.byref(i), C.sizeof(a.INPUT)); print("send ret", n, "err", k.GetLastError())
