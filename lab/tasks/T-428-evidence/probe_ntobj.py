"""Проверка: открыт ли каталог «notes» через объектный менеджер окна с NT-относительным именем."""
import ctypes
from ctypes import wintypes
import os, tempfile

ntdll = ctypes.WinDLL("ntdll")
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.CreateFileW.restype = wintypes.HANDLE
k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
k32.CloseHandle.argtypes = [wintypes.HANDLE]
INVALID = wintypes.HANDLE(-1).value

class UNICODE_STRING(ctypes.Structure):
    _fields_ = [("Length", wintypes.USHORT), ("MaximumLength", wintypes.USHORT), ("Buffer", ctypes.c_void_p)]
class OBJECT_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("Length", wintypes.ULONG), ("RootDirectory", wintypes.HANDLE), ("ObjectName", ctypes.POINTER(UNICODE_STRING)), ("Attributes", wintypes.ULONG), ("SecurityDescriptor", ctypes.c_void_p), ("SecurityQualityOfService", ctypes.c_void_p)]
class IO_STATUS_BLOCK(ctypes.Structure):
    _fields_ = [("Status", ctypes.c_void_p), ("Information", ctypes.c_void_p)]
ntdll.NtOpenFile.argtypes = [ctypes.POINTER(wintypes.HANDLE), wintypes.ULONG, ctypes.POINTER(OBJECT_ATTRIBUTES), ctypes.POINTER(IO_STATUS_BLOCK), wintypes.ULONG, wintypes.ULONG]
ntdll.RtlNtStatusToDosError.argtypes = [ctypes.c_long]; ntdll.RtlNtStatusToDosError.restype = wintypes.ULONG

def nt_open(root, name):
    us = UNICODE_STRING(); _buf = ctypes.create_unicode_buffer(name); us.Buffer = ctypes.cast(_buf, ctypes.c_void_p); us.Length = len(name) * 2; us.MaximumLength = us.Length + 2
    oa = OBJECT_ATTRIBUTES(); oa.Length = ctypes.sizeof(OBJECT_ATTRIBUTES); oa.RootDirectory = root; oa.ObjectName = ctypes.pointer(us); oa.Attributes = 0x40
    h = wintypes.HANDLE(); ios = IO_STATUS_BLOCK()
    st = ntdll.NtOpenFile(ctypes.byref(h), 0x00100001 | 0x00100000 | 0x00000080 | 0x0001, ctypes.byref(oa), ctypes.byref(ios), 7, 0x00200000 | 0x00000040)
    return h.value, ntdll.RtlNtStatusToDosError(st & 0xffffffff)

td = tempfile.mkdtemp(); ws = os.path.join(td, "ws"); os.mkdir(ws); os.mkdir(os.path.join(ws, "notes"))
with open(os.path.join(ws, "notes", "a.md"), "w") as f: f.write("x")
root = k32.CreateFileW(ws, 0x80000000, 7, None, 3, 0x02000000 | 0x00200000, None)
for name in ["notes", "..", "C:/Windows"]:
    h, err = nt_open(root, name)
    print(repr(name), "->", bool(h and h != INVALID), "err", err)
    if h and h != INVALID:
        k32.CloseHandle(wintypes.HANDLE(h))
h, err = nt_open(root, "notes")
fh, ferr = None, None
if h and h != INVALID:
    name = "a.md"
    us = UNICODE_STRING(); _buf = ctypes.create_unicode_buffer(name); us.Buffer = ctypes.cast(_buf, ctypes.c_void_p); us.Length = len(name) * 2; us.MaximumLength = us.Length + 2
    oa = OBJECT_ATTRIBUTES(); oa.Length = ctypes.sizeof(OBJECT_ATTRIBUTES); oa.RootDirectory = wintypes.HANDLE(h); oa.ObjectName = ctypes.pointer(us)
    fh = wintypes.HANDLE(); ios = IO_STATUS_BLOCK()
    st = ntdll.NtOpenFile(ctypes.byref(fh), 0x00100000, ctypes.byref(oa), ctypes.byref(ios), 7, 0x00200000)
    print("file via dir handle:", bool(fh.value and fh.value != INVALID), "err", ntdll.RtlNtStatusToDosError(st & 0xffffffff))
    if fh.value and fh.value != INVALID:
        k32.CloseHandle(fh)
    k32.CloseHandle(wintypes.HANDLE(h))
k32.CloseHandle(root)



