import ctypes
from ctypes import wintypes
import os, sys, tempfile

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateFileW.restype = wintypes.HANDLE
k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
k32.CloseHandle.argtypes = [wintypes.HANDLE]

GR = 0x80000000
SH = 7
OPEN = 3
BUF = 0

def try_open(name, root=None):
    h = k32.CreateFileW(name, GR, SH, None, OPEN, BUF | 0x02000000 | 0x00200000, wintypes.HANDLE(root) if root else None)
    if h in (None, wintypes.HANDLE(-1).value):
        return None, ctypes.get_last_error()
    return h, 0

td = tempfile.mkdtemp()
ws = os.path.join(td, "ws"); os.mkdir(ws); os.mkdir(os.path.join(ws, "notes"))
root, err = try_open(ws)
print("root", root, err)
for variant in ["notes", "\\notes", "\\\\?\\" + os.path.join(ws, "notes"), "note", "\\" + os.path.join(ws, "notes")]:
    h, err = try_open(variant, root)
    print(repr(variant), "->", h, err)
    if h:
        k32.CloseHandle(h)
k32.CloseHandle(root)
