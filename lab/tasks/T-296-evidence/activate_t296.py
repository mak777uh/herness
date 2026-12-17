"""T-291: restart active room_ui on 8791 with T-290 host finalization live, guarded.

Preserves HERNESS_ORPHAN_RECOVERY=1 and --orphan-recovery (T-284 activation).
No new LLM/ask, no prompt/bank/answer edits, no active intake deletion. If
active_guard is busy, abort without stopping anything.
"""
from __future__ import annotations
import hashlib, json, os, subprocess, sys, time, urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\111\herness")
EV = Path(__file__).resolve().parent
PY = r"C:\Users\Admin\AppData\Local\Programs\Python\Python313\python.exe"
OLD_PID = 9624
PORT = 8791
OUT = EV / "active-room-ui-v5.out.txt"
ERR = EV / "active-room-ui-v5.err.txt"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from bin import active_guard  # noqa: E402


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""


def workers() -> list:
    return active_guard._active_worker(), active_guard.detect(ROOT)


def http_status(path: str = "/history") -> int:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", timeout=4) as r:
            r.read()
            return r.status
    except Exception:
        return 0


def listeners() -> list[str]:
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


def cmdline(pid: int) -> str:
    try:
        out = subprocess.check_output([
            "powershell", "-NoProfile", "-Command",
            f"(Get-CimInstance Win32_Process -Filter 'ProcessId={pid}').CommandLine",
        ], text=True, encoding="utf-8", errors="replace", timeout=20)
        return out.strip()
    except Exception as exc:
        return f"ERR:{type(exc).__name__}"


def snapshot() -> dict:
    w, d = workers()
    files = sorted((ROOT / "intake").glob("T-*.json"))
    hist = ROOT / "intake" / "history.jsonl"
    stream = ROOT / "runs" / "accept" / "stream.jsonl"
    last = None
    if stream.exists():
        try:
            lines = [x.strip() for x in stream.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()]
            if lines:
                last = json.loads(lines[-1])
        except Exception:
            last = None
    ledger = ROOT / "runs" / "orphan-recovery.jsonl"
    warm = ROOT / "runs" / "accept" / "warm.json"
    warm_data = {}
    if warm.exists():
        try:
            warm_data = json.loads(warm.read_text(encoding="utf-8"))
        except Exception:
            warm_data = {}
    return {
        "at": now(), "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "room_ui_pid": int(listeners()[0]) if listeners() else None,
        "listeners": listeners(), "gui_pid": 31092,
        "guard_worker": w, "guard_detect": d,
        "intake_files": [p.name for p in files],
        "intake_hashes": {p.name: sha(p) for p in files},
        "history_sha": sha(hist), "ledger_exists": ledger.is_file(),
        "ledger_sha": sha(ledger) if ledger.is_file() else "",
        "stream_last": last,
        "warm": {"daemon_pid": warm_data.get("daemon_pid"), "qemu_pid": warm_data.get("qemu_pid"),
                 "port": warm_data.get("port"), "ready": warm_data.get("ready")},
    }


def main() -> int:
    EV.mkdir(parents=True, exist_ok=True)
    before = snapshot()
    before_cmd = cmdline(OLD_PID)
    record = {"at": now(), "before": before, "old_pid": OLD_PID, "old_command": before_cmd,
              "port": PORT, "env": {"HERNESS_ORPHAN_RECOVERY": "1", "HERNESS_WARM_PRESTART": "1"},
              "command": [PY, "-u", str(ROOT / "bin" / "room_ui.py"), "--port", str(PORT), "--orphan-recovery"],
              "out_path": str(OUT), "err_path": str(ERR)}
    busy = bool(before["guard_worker"] or before["guard_detect"])
    record["guard_before"] = [before["guard_worker"], before["guard_detect"]]
    if busy:
        record["result"] = "STOPPED_GUARD_BUSY"
        (EV / "activation-v5.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("STOP: active guard busy", before["guard_worker"], before["guard_detect"])
        return 2
    if before["listeners"] != [str(OLD_PID)] or "room_ui.py" not in before_cmd or "--orphan-recovery" not in before_cmd:
        record["result"] = "STOPPED_UNEXPECTED_ACTIVE_STATE"
        (EV / "activation-v5.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("STOP: unexpected active PID/listener/command", before["listeners"], before_cmd)
        return 3
    if before["listeners"] and http_status("/history") != 200:
        record["result"] = "STOPPED_OLD_HTTP_NOT_OK"
        (EV / "activation-v5.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("STOP: old room_ui /history not 200")
        return 4
    # Do not stop warm: it is idle/ready and not the host finalization process.
    record["warm_untouched"] = False  # warm was idle-stopped by its own daemon; this script never stops warm
    subprocess.run(["taskkill", "/PID", str(OLD_PID), "/F"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    for _ in range(40):
        if not listeners():
            break
        time.sleep(0.25)
    record["port_free_after_stop"] = not listeners()
    if listeners():
        record["result"] = "STOPPED_PORT_NOT_FREE"
        (EV / "activation-v5.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("STOP: port 8791 did not free")
        return 5
    env = os.environ.copy()
    env["HERNESS_ORPHAN_RECOVERY"] = "1"
    env["HERNESS_WARM_PRESTART"] = "1"
    out = open(OUT, "ab", buffering=0)
    err = open(ERR, "ab", buffering=0)
    proc = subprocess.Popen(record["command"], cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                            creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    record["new_pid"] = proc.pid
    ok = False
    for _ in range(300):
        time.sleep(0.5)
        if http_status("/history") == 200:
            ok = True
            break
        if proc.poll() is not None:
            break
    record["http_history_ok"] = ok
    record["new_process_poll"] = proc.poll()
    record["listeners_after"] = listeners()
    record["new_command"] = cmdline(proc.pid)
    record["log_out_tail"] = OUT.read_text(encoding="utf-8", errors="replace").splitlines()[-20:] if OUT.exists() else []
    record["log_err_tail"] = ERR.read_text(encoding="utf-8", errors="replace").splitlines()[-20:] if ERR.exists() else []
    record["http_root_ok"] = http_status("/") == 200
    record["after"] = snapshot()
    record["guard_after"] = [record["after"]["guard_worker"], record["after"]["guard_detect"]]
    record["intake_history_unchanged"] = (
        before["intake_files"] == record["after"]["intake_files"]
        and before["intake_hashes"] == record["after"]["intake_hashes"]
        and before["history_sha"] == record["after"]["history_sha"]
    )
    record["warm_unchanged"] = before["warm"] == record["after"]["warm"]
    record["gui_alive"] = subprocess.run(["tasklist", "/FI", "PID eq 31092", "/NH"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    record["hook_enabled_summary"] = any("orphan recovery:" in line for line in record["log_out_tail"])
    record["result"] = "ACTIVE_RESTARTED" if (ok and record["http_root_ok"]) else "STOPPED_HTTP_FAILED"
    (EV / "activation-v5.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: record[k] for k in ("old_pid", "new_pid", "http_history_ok", "http_root_ok", "listeners_after", "intake_history_unchanged", "warm_unchanged", "hook_enabled_summary", "log_out_tail", "log_err_tail", "result")}, ensure_ascii=False, indent=1))
    return 0 if ok and record["http_root_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
