"""T-284: restart active room_ui with HERNESS_ORPHAN_RECOVERY=1 under active guard."""
from __future__ import annotations
import json, os, signal, subprocess, sys, time, urllib.request
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = Path(__file__).resolve().parent
PY = r"C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe"
OLD_PID = 29972
PORT = 8791
OUT = EV / "active-room-ui-v3.out.txt"
ERR = EV / "active-room-ui-v3.err.txt"


def worker_check():
    sys.path.insert(0, str(ROOT))
    from bin import active_guard
    return active_guard._active_worker(), active_guard.detect(ROOT)


def http_ok():
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/history", timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


def port_free():
    return not any(True for _ in _listeners())


def _listeners():
    # no psutil dependency: query netstat output for LISTENING on port
    try:
        out = subprocess.check_output(["netstat", "-ano", "-p", "TCP"], text=True, encoding="utf-8", errors="replace")
    except Exception:
        return []
    rows = []
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[0].upper() == "TCP" and parts[1].endswith(f":{PORT}") and parts[3].upper() == "LISTENING":
            rows.append(parts[-1])
    return rows


def main():
    before = worker_check()
    if before[0] or before[1]:
        (EV / "activation-stop-busy.json").write_text(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "worker": before[0], "detect": before[1]}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("BUSY: active guard not free", before)
        return 2
    if not os.path.exists(f"C:\\111\\herness\\bin\\room_ui.py"):
        raise SystemExit("room_ui missing")
    if not http_ok():
        raise SystemExit("old room_ui /history not ok before stop")
    record = {"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "old_pid": OLD_PID, "port": PORT, "env": {"HERNESS_ORPHAN_RECOVERY": "1"}, "command": [PY, "-u", str(ROOT / "bin" / "room_ui.py"), "--port", str(PORT), "--orphan-recovery"], "guard_before": list(before)}
    # Stop old active room_ui (PID verified by caller before this script).
    subprocess.run(["taskkill", "/PID", str(OLD_PID), "/F"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    for _ in range(40):
        if port_free():
            break
        time.sleep(0.25)
    record["port_free_after_stop"] = port_free()
    if not port_free():
        raise SystemExit("port 8791 did not free")
    env = os.environ.copy()
    env["HERNESS_ORPHAN_RECOVERY"] = "1"
    env["HERNESS_WARM_PRESTART"] = "1"
    out = open(OUT, "ab", buffering=0)
    err = open(ERR, "ab", buffering=0)
    proc = subprocess.Popen(record["command"], cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err, creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    record["new_pid"] = proc.pid
    ok = False
    for _ in range(240):
        time.sleep(0.5)
        if http_ok():
            ok = True
            break
        if proc.poll() is not None:
            break
    record["http_history_ok"] = ok
    record["new_process_poll"] = proc.poll()
    record["listeners_after"] = _listeners()
    record["log_out_tail"] = OUT.read_text(encoding="utf-8", errors="replace").splitlines()[-20:] if OUT.exists() else []
    record["log_err_tail"] = ERR.read_text(encoding="utf-8", errors="replace").splitlines()[-20:] if ERR.exists() else []
    (EV / "activation-v3.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, ensure_ascii=False, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
