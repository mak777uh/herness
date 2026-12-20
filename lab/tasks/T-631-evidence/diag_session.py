import ctypes as C, os
k=C.windll.kernel32; u=C.windll.user32
k.GetCurrentProcess.restype=C.c_void_p; k.GetCurrentThreadId.restype=C.c_uint32
pid=k.GetCurrentProcess(); sess=C.c_uint32(0); k.ProcessIdToSessionId.argtypes=[C.c_uint32, C.POINTER(C.c_uint32)]; k.ProcessIdToSessionId(os.getpid(), C.byref(sess))
print("python pid", os.getpid(), "session", sess.value, "window station", k.GetProcessWindowStation())
u.OpenInputDesktop.argtypes=[C.c_uint32, C.c_int, C.c_uint32]; u.OpenInputDesktop.restype=C.c_void_p
d=u.OpenInputDesktop(0, False, 0x0100 | 0x0002)
print("OpenInputDesktop", d, "err", k.GetLastError())
u.GetThreadDesktop.argtypes=[C.c_uint32]; u.GetThreadDesktop.restype=C.c_void_p
print("thread desktop", u.GetThreadDesktop(k.GetCurrentThreadId()))
buf=C.create_unicode_buffer(256); need=C.c_uint32(0)
u.GetUserObjectInformationW.argtypes=[C.c_void_p, C.c_int, C.c_wchar_p, C.c_uint32, C.POINTER(C.c_uint32)]
for h,name in ((u.GetThreadDesktop(k.GetCurrentThreadId()), "thread"), (d, "input")):
    if h:
        u.GetUserObjectInformationW(C.c_void_p(h), 2, buf, 512, C.byref(need)); print(name, "desktop name", buf.value)
print("SendInput blocked by UIPI? GetLastError", k.GetLastError())
# Check integrity level?
import ctypes.wintypes as wt
adv=C.windll.advapi32; h=wt.HANDLE(); adv.OpenProcessToken.argtypes=[wt.HANDLE, wt.DWORD, C.POINTER(wt.HANDLE)]; ok=adv.OpenProcessToken(k.GetCurrentProcess(), 8, C.byref(h)); print("token ok", ok)
