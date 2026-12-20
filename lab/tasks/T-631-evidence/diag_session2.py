import ctypes as C, os
k=C.windll.kernel32; u=C.windll.user32
k.GetCurrentThreadId.restype=C.c_uint32
sess=C.c_uint32(0); k.ProcessIdToSessionId.argtypes=[C.c_uint32, C.POINTER(C.c_uint32)]; k.ProcessIdToSessionId(os.getpid(), C.byref(sess))
u.GetProcessWindowStation.restype=C.c_void_p; u.GetThreadDesktop.argtypes=[C.c_uint32]; u.GetThreadDesktop.restype=C.c_void_p
print("python pid", os.getpid(), "session", sess.value, "winsta", u.GetProcessWindowStation(), "desk", u.GetThreadDesktop(k.GetCurrentThreadId()))
u.OpenInputDesktop.argtypes=[C.c_uint32, C.c_int, C.c_uint32]; u.OpenInputDesktop.restype=C.c_void_p
d=u.OpenInputDesktop(0, False, 0x0100 | 0x0002); print("OpenInputDesktop", d, "err", k.GetLastError())
print("foreground", u.GetForegroundWindow())
from ctypes import wintypes as W
buf=C.create_unicode_buffer(256); need=W.DWORD(0)
u.GetUserObjectInformationW.argtypes=[C.c_void_p, C.c_int, C.c_wchar_p, W.DWORD, C.POINTER(W.DWORD)]
for h,name in ((u.GetProcessWindowStation(), "winsta"), (u.GetThreadDesktop(k.GetCurrentThreadId()), "threaddesk"), (d, "inputdesk")):
    if h:
        ok=u.GetUserObjectInformationW(C.c_void_p(h), 2, buf, 512, C.byref(need)); print(name, "name", buf.value, ok)
# Try a click test to Chrome? no. Check cursor moves
u.SetCursorPos(160,202); p=(C.c_long*2)(); u.GetCursorPos(C.byref(p)); print("cursor after SetCursorPos", list(p))
u.SetCursorPos(400,400); u.GetCursorPos(C.byref(p)); print("cursor at 400", list(p))
