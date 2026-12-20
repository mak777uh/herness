#!/usr/bin/env python
"""Контроллер тёплого hidden-desktop агента.

Запуск: python -B hd_agent_ctl.py spawn|cmd '<json>'|stop|status
spawn — поднимает hd_agent.py на hidden desktop (detached).
cmd   — добавляет JSON-команду в hd_cmd.jsonl, ждёт ответ по id.
stop  — создаёт hd_agent_done -> воркер завершается.
"""
import ctypes
import ctypes.wintypes as wt
import json
import sys
import time
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
CMD = HERE / "hd_cmd.jsonl"
RESP = HERE / "hd_resp.jsonl"
DONE = HERE / "hd_agent_done"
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

def spawn():
    for f in (CMD, RESP, DONE):
        if f.exists():
            f.unlink()
    hdesk = u32.CreateDesktopW(DESK, None, None, 0, GENERIC_ALL, None)
    if not hdesk:
        hdesk = u32.OpenDesktopW(DESK, 0, False, GENERIC_ALL)
    print(json.dumps({"desktop": DESK, "hdesk": int(hdesk) if hdesk else 0}))
    if not hdesk:
        sys.exit("no desktop")
    si = SI(); si.cb = ctypes.sizeof(SI); si.lpDesktop = f"WinSta0\\{DESK}"
    pi = PI()
    cmdline = f'"{sys.executable}" -B "{HERE / "hd_agent.py"}" "{CMD}" "{RESP}" "{DONE}"'
    ok = k32.CreateProcessW(None, cmdline, None, None, False, 0, None, None,
                            ctypes.byref(si), ctypes.byref(pi))
    print(json.dumps({"launched": bool(ok), "pid": int(pi.dwProcessId) if ok else 0}))

def send(payload, timeout=30):
    cid = uuid.uuid4().hex[:8]
    payload = dict(payload); payload["id"] = cid
    # запоминаем позицию RESP
    pos = RESP.stat().st_size if RESP.exists() else 0
    with CMD.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=False) + "\n")
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout:
        time.sleep(0.03)
        if RESP.exists() and RESP.stat().st_size > pos:
            with RESP.open(encoding="utf-8", errors="replace") as f:
                f.seek(pos)
                for line in f:
                    try:
                        r = json.loads(line)
                    except Exception:
                        continue
                    if r.get("id") == cid:
                        r["_rtt_ms"] = round((time.perf_counter()-t0)*1000,1)
                        return r
    return {"ok": False, "verdict": "UNKNOWN", "error": "timeout"}

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    a = sys.argv[1]
    if a == "spawn":
        spawn(); return
    if a == "stop":
        DONE.touch(exist_ok=True); print("stop sent"); return
    if a == "status":
        print(json.dumps({"cmd_exists": CMD.exists(), "resp_exists": RESP.exists(),
                          "done": DONE.exists(),
                          "resp_tail": RESP.read_text(encoding='utf8',errors='replace').splitlines()[-3:] if RESP.exists() else []},
                         ensure_ascii=False, indent=1)); return
    if a == "cmd":
        payload = json.loads(sys.argv[2])
        r = send(payload, timeout=float(sys.argv[3]) if len(sys.argv)>3 else 30)
        print(json.dumps(r, ensure_ascii=False, indent=1)); return
    print("unknown", a)

if __name__ == "__main__":
    main()
