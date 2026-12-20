import ctypes as C
u=C.windll.user32
r1=C.c_ulong(); r2=C.c_ulong()
print("GetLastInputInfo:", u.GetLastInputInfo(C.byref(r1)))
k=C.windll.kernel32
# whether there is a low-level hook? not needed.
# Check BlockInput? no.
# check if desktop session is locked via WTS
try:
    wts=C.windll.wtsapi32; wts.WTSQuerySessionInformationW.argtypes=[C.c_void_p, C.c_uint, C.c_int, C.c_void_p, C.c_void_p]
    buf=C.c_void_p(); n=C.c_ulong()
    ok=wts.WTSQuerySessionInformationW(None, 1, 14, C.byref(buf), C.byref(n)); print("WTS 14 ok", ok)
except Exception as e: print("wts err", e)
