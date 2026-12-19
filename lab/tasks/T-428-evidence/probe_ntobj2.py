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

def nt_open(root, name, access):
    buf = ctypes.create_unicode_buffer(name)
    us = UNICODE_STRING(); us.Buffer = ctypes.cast(buf, ctypes.c_void_p); us.Length = len(name) * 2; us.MaximumLength = us.Length + 2
    oa = OBJECT_ATTRIBUTES(); oa.Length = ctypes.sizeof(OBJECT_ATTRIBUTES); oa.RootDirectory = root; oa.ObjectName = ctypes.pointer(us); oa.Attributes = 0x40
    h = wintypes.HANDLE(); ios = IO_STATUS_BLOCK()
    st = ntdll.NtOpenFile(ctypes.byref(h), access, ctypes.byref(oa), ctypes.byref(ios), 7, 0x00200000 | 0x00000040 | 0x00000020)
    return h.value, ntdll.RtlNtStatusToDosError(st & 0xffffffff)

td = tempfile.mkdtemp(); ws = os.path.join(td, "ws"); os.mkdir(ws); os.mkdir(os.path.join(ws, "notes"))
with open(os.path.join(ws, "notes", "a.md"), "w") as f: f.write("x")
for access in (0x80, 0x00100001 | 0x80 | 0x00100000, 0x120189):
    root = k32.CreateFileW(ws, 0x80000000, 7, None, 3, 0x02000000 | 0x00200000, None)
    for name in ["notes", ".."]:
        h, err = nt_open(root, name, access)
        print(hex(access), repr(name), "->", bool(h and h != INVALID), "err", err)
        if h and h != INVALID:
            k32.CloseHandle(wintypes.HANDLE(h))
    k32.CloseHandle(root)
