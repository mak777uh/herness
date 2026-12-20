#!/usr/bin/env python
"""Launch any python script ON the hidden 'herness' desktop (creates it if needed).

Usage: python -B hd_launch.py <script.py> [args...]
"""
import ctypes
import ctypes.wintypes as wt
import json
import sys
from pathlib import Path

u32 = ctypes.windll.user32
k32 = ctypes.windll.kernel32
DESK = "herness"
GENERIC_ALL = 0x10000000

class SI(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("lpReserved", wt.LPWSTR), ("lpDesktop", wt.LPWSTR),
                ("lpTitle", wt.LPWSTR), ("dwX", wt.DWORD), ("dwY", wt.DWORD),
                ("dwXSize", wt.DWORD), ("dwYSize", wt.DWORD), ("dwXCountChars", wt.DWORD),
                ("dwYCountChars", wt.DWORD), ("dwFillAttribute", wt.DWORD),
                ("dwFlags", wt.DWORD), ("wShowWindow", wt.WORD), ("cbReserved2", wt.WORD),
                ("lpReserved2", ctypes.c_void_p), ("hStdInput", wt.HANDLE),
                ("hStdOutput", wt.HANDLE), ("hStdError", wt.HANDLE)]

class PI(ctypes.Structure):
    _fields_ = [("hProcess", wt.HANDLE), ("hThread", wt.HANDLE),
                ("dwProcessId", wt.DWORD), ("dwThreadId", wt.DWORD)]

def main():
    script = Path(sys.argv[1]).resolve()
    args = " ".join(f'"{a}"' for a in sys.argv[2:])
    hdesk = u32.CreateDesktopW(DESK, None, None, 0, GENERIC_ALL, None)
    created = bool(hdesk)
    if not hdesk:
        hdesk = u32.OpenDesktopW(DESK, 0, False, GENERIC_ALL)
    print(json.dumps({"desktop": DESK, "hdesk": int(hdesk) if hdesk else 0,
                      "created": created}))
    if not hdesk:
        sys.exit("no desktop")
    si = SI(); si.cb = ctypes.sizeof(SI); si.lpDesktop = f"WinSta0\\{DESK}"
    pi = PI()
    cmd = f'"{sys.executable}" -B "{script}" {args}'
    ok = k32.CreateProcessW(None, cmd, None, None, False, 0, None, None,
                            ctypes.byref(si), ctypes.byref(pi))
    print(json.dumps({"launched": bool(ok), "pid": int(pi.dwProcessId) if ok else 0}))
    if ok:
        k32.WaitForSingleObject(pi.hProcess, 0xFFFFFFFF)
        rc = wt.DWORD(); k32.GetExitCodeProcess(pi.hProcess, ctypes.byref(rc))
        print(json.dumps({"exit": int(rc.value)}))

if __name__ == "__main__":
    main()
