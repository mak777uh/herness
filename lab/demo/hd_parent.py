#!/usr/bin/env python
"""Hidden-desktop PoC parent — creates 'herness' desktop and launches worker on it.

Usage: python -B lab/demo/hd_parent.py
All child processes get STARTUPINFO.lpDesktop='WinSta0\\herness' -> invisible.
"""
import ctypes
import ctypes.wintypes as wt
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
u32 = ctypes.windll.user32
k32 = ctypes.windll.kernel32

DESK = "herness"
GENERIC_ALL = 0x10000000

class STARTUPINFOW(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("lpReserved", wt.LPWSTR), ("lpDesktop", wt.LPWSTR),
                ("lpTitle", wt.LPWSTR), ("dwX", wt.DWORD), ("dwY", wt.DWORD),
                ("dwXSize", wt.DWORD), ("dwYSize", wt.DWORD), ("dwXCountChars", wt.DWORD),
                ("dwYCountChars", wt.DWORD), ("dwFillAttribute", wt.DWORD),
                ("dwFlags", wt.DWORD), ("wShowWindow", wt.WORD), ("cbReserved2", wt.WORD),
                ("lpReserved2", ctypes.c_void_p), ("hStdInput", wt.HANDLE),
                ("hStdOutput", wt.HANDLE), ("hStdError", wt.HANDLE)]

class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [("hProcess", wt.HANDLE), ("hThread", wt.HANDLE),
                ("dwProcessId", wt.DWORD), ("dwThreadId", wt.DWORD)]

def main():
    t0 = time.perf_counter()
    # 1) create desktop in OUR window station (WinSta0 for interactive session)
    hdesk = u32.CreateDesktopW(DESK, None, None, 0, GENERIC_ALL, None)
    print(json.dumps({"create_desktop": bool(hdesk), "hdesk": int(hdesk) if hdesk else 0}))
    if not hdesk:
        # maybe already exists -> open it
        hdesk = u32.OpenDesktopW(DESK, 0, False, GENERIC_ALL)
        print(json.dumps({"open_desktop": bool(hdesk), "hdesk": int(hdesk) if hdesk else 0}))
    if not hdesk:
        sys.exit("no desktop")

    # 2) launch worker on it
    si = STARTUPINFOW(); si.cb = ctypes.sizeof(STARTUPINFOW)
    si.lpDesktop = f"WinSta0\\{DESK}"
    pi = PROCESS_INFORMATION()
    cmd = f'"{sys.executable}" -B "{HERE / "hd_worker.py"}" "{HERE / "hd_result.json"}" "{HERE / "hd_notepad.png"}"'
    ok = k32.CreateProcessW(None, cmd, None, None, False, 0, None, None,
                            ctypes.byref(si), ctypes.byref(pi))
    print(json.dumps({"launch_worker": bool(ok), "pid": int(pi.dwProcessId) if ok else 0}))
    if not ok:
        sys.exit("CreateProcess failed")
    k32.WaitForSingleObject(pi.hProcess, 0xFFFFFFFF)
    rc = wt.DWORD()
    k32.GetExitCodeProcess(pi.hProcess, ctypes.byref(rc))
    print(json.dumps({"worker_exit": int(rc.value),
                      "elapsed_s": round(time.perf_counter()-t0,2)}))

if __name__ == "__main__":
    main()
