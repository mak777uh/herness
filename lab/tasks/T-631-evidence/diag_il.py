import ctypes as C
from ctypes import wintypes as W
k=C.windll.kernel32; a=C.windll.advapi32
h=W.HANDLE()
a.OpenProcessToken(k.GetCurrentProcess(), 8, C.byref(h))
buf=C.c_ubyte(64); n=W.DWORD(0)
a.GetTokenInformation(h, 18, buf, 64, C.byref(n))
v=int.from_bytes(bytes(buf[:4]), "little")
print("integrity RID", hex(v), "=>", {0x1000:"Low",0x2000:"Medium",0x3000:"High",0x4000:"System"}.get(v,"?"))
# UIPI: check GetProcessMitigationPolicy?
print("GetLastError", k.GetLastError())
