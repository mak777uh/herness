import ctypes as C
wts=C.windll.wtsapi32
wts.WTSQuerySessionInformationW.argtypes=[C.c_void_p, C.c_uint, C.c_int, C.POINTER(C.c_void_p), C.POINTER(C.c_ulong)]
buf=C.c_void_p(); n=C.c_ulong()
ok=wts.WTSQuerySessionInformationW(None, 1, 14, C.byref(buf), C.byref(n))
print("WTS state ok", ok, "n", n.value)
if ok and buf.value:
    # buf is pointer to string
    import ctypes
    val=ctypes.cast(buf, ctypes.POINTER(ctypes.c_ulong))
    print("state code", val[0])
