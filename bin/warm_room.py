"""T37.2 (D-59/task-37, herness E-037 = TASK37-SPEED-R1 = lab E-009/E-008): тёплая комната.

Один QEMU+hs-core (warm-bridge) живёт между задачами. Задача приходит по serial/stdio с
маркером, исполняется тем же loopmod/политикой/грантами, журнал возвращается hex-строкой;
хост пишет его в runs/accept/journal.bin и прогоняет тот же accept.py. Клиент — только
локальный loopback (127.0.0.1) + токен в runs/accept/warm.json, без внешнего доступа.
Секреты провайдера не передаются и не печатаются: в комнате тот же bridge-token, что и в
холодном loop-bridge.

Режимы:
  python bin/warm_room.py --daemon            # сервер (запускается клиентом detached)
  python bin/warm_room.py --handshake [--stop] # boot-handshake без LLM (/ask не нужен)
  python bin/warm_room.py --ask --criteria ... --out ... [--seconds N]  # клиент (env HS_TASK)
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs" / "accept"
STATE = RUNS / "warm.json"
ERROR = RUNS / "warm-error.txt"
DAEMON = Path(__file__).resolve()
MARKER = "@@T37@@"
PORT = int(os.environ.get("HERNESS_WARM_PORT", "8796"))
# D-96/task-82 speed next: не гасить тёплую комнату после 10 мин простоя, пока UI жив
# (первый ask после паузы платил boot ~4.3 с). Настраивается env; 1 час по умолчанию.
IDLE_SEC = float(os.environ.get("HERNESS_WARM_IDLE_SEC", "3600"))
QEMU = r"C:\Program Files\qemu\qemu-system-x86_64.exe"
BRIDGE_TOKEN_FILE = Path(r"C:\111\env\bridge-token.txt")
BASE_TOOLS = ["search", "list", "read"]
IS_WINDOWS = os.name == "nt"
DETACHED = 0x00000008 | 0x00000200 if IS_WINDOWS else 0
NO_WINDOW = 0x08000000 if IS_WINDOWS else 0

# T-254 (audit 17.12-3 P0): delivery outcomes. Once sendall is attempted P0
# must never fall back to a cold execution, even if the write/read failed.
OUTCOME_NOT_SENT = "not_sent"
OUTCOME_POSSIBLY_SENT = "possibly_sent"
OUTCOME_COMPLETED = "completed"
OUTCOMES = (OUTCOME_NOT_SENT, OUTCOME_POSSIBLY_SENT, OUTCOME_COMPLETED)


def _reason(code: str, stage: str, detail: object = "") -> dict:
    return {"code": str(code), "stage": str(stage), "detail": str(detail)[:400]}


def _outcome(outcome: str, ok: bool, code: str, stage: str, detail: object = "",
             error: str | None = None, **extra) -> dict:
    payload = {"ok": bool(ok), "outcome": outcome,
               "sent": outcome != OUTCOME_NOT_SENT,
               "reason": _reason(code, stage, detail)}
    if error is not None:
        payload["error"] = error
    elif not ok:
        payload["error"] = str(detail) or code
    payload.update(extra)
    return payload


def _log(text: str) -> None:
    try:
        RUNS.mkdir(parents=True, exist_ok=True)
        with open(RUNS / "warm.log", "a", encoding="utf-8") as fh:
            fh.write(f"{datetime.now().isoformat(timespec='seconds')} {text}\n")
    except OSError:
        pass


def _atomic_write(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _read_state() -> dict | None:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        if IS_WINDOWS:
            out = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
                capture_output=True, text=True, timeout=5,
            )
            return str(pid) in out.stdout
        os.kill(pid, 0)
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def _process_name(pid: int) -> str:
    try:
        out = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=5,
        )
        return out.stdout.split(",")[0].strip('"') if out.stdout else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def _kill_pid(pid: int) -> None:
    try:
        if IS_WINDOWS:
            subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, timeout=10)
        else:
            os.kill(pid, 9)
    except (OSError, subprocess.SubprocessError):
        pass


def _cleanup_orphan() -> None:
    state = _read_state()
    if not state:
        return
    daemon_pid = int(state.get("daemon_pid") or 0)
    qemu_pid = int(state.get("qemu_pid") or 0)
    if daemon_pid and daemon_pid != os.getpid() and _pid_alive(daemon_pid):
        return  # живой демон; новый не нужен
    if qemu_pid and _pid_alive(qemu_pid) and "qemu" in _process_name(qemu_pid).lower():
        _log(f"cleanup: убит orphan qemu pid={qemu_pid}")
        _kill_pid(qemu_pid)
    try:
        STATE.unlink(missing_ok=True)
    except OSError:
        pass


class WarmRoom:
    def __init__(self, port: int = PORT):
        self.port = port
        self.ctrl_port = port + 1000
        self.token = secrets.token_hex(16)
        self.proc: subprocess.Popen | None = None
        self.ready = threading.Event()
        self.ready_payload: dict = {}
        self.lock = threading.Lock()
        self.responses: dict[str, dict] = {}
        self.dead = False
        self.boot_ms = 0
        self.last_active = time.time()
        self.started_at = datetime.now().isoformat(timespec="seconds")
        self.reader: threading.Thread | None = None
        self.tail: list[str] = []

    # ---- QEMU / initramfs ----
    def _initramfs(self) -> None:
        token = BRIDGE_TOKEN_FILE.read_text(encoding="utf-8").strip()
        env = os.environ.copy()
        for key in ("HS_TASK", "HS_BUDGET", "HS_SCOPE", "HS_HOST_RUN", "HS_HOST_SESSION", "HS_CHAT"):
            env.pop(key, None)
        env.update({
            "HS_MODE": "warm-bridge",
            "HS_BRIDGE_TOKEN": token,
            "HS_BRIDGE_MODEL": os.environ.get("HS_BRIDGE_MODEL", "deepseek-v4.1-flash"),
            "HS_BRIDGE_HOST": "10.0.2.2",
            "HS_TOOLS": json.dumps(BASE_TOOLS),
            "HS_KERNEL": "vmlinuz-own-hardened2",
        })
        proc = subprocess.run(
            [sys.executable, str(ROOT / "bin" / "make_initramfs.py")],
            cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if proc.returncode != 0:
            raise RuntimeError(f"initramfs: {proc.stderr.strip() or proc.stdout.strip()[-300:]}")

    def _image(self) -> str:
        room = json.loads((ROOT / "lab" / "room.json").read_text(encoding="utf-8"))
        return str(ROOT / room["image"])

    def _start(self) -> None:
        self.ready.clear()
        self.responses.clear()
        self.dead = False
        self.tail = []
        self._initramfs()
        boot = ROOT / "core-rs" / "boot"
        args = [
            QEMU, "-m", "512", "-smp", "1",
            "-kernel", str(boot / "vmlinuz-own-hardened2"),
            "-initrd", str(boot / "initramfs.cpio.gz"),
            "-device", "virtio-rng-pci",
            "-drive", f"file={self._image()},format=raw,if=virtio",
            "-append", "console=ttyS0 panic=-1 ip=10.0.2.15::10.0.2.2:255.255.255.0::eth0:off",
            "-nographic", "-no-reboot",
            "-netdev", f"user,id=n0,hostfwd=tcp:127.0.0.1:{self.ctrl_port}-:8798",
            "-device", "virtio-net-pci,netdev=n0",
            "-accel", "whpx",
        ]
        started = time.time()
        self.proc = subprocess.Popen(
            args, cwd=str(ROOT), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
            bufsize=1, creationflags=NO_WINDOW,
        )
        self.reader = threading.Thread(target=self._read_loop, daemon=True)
        self.reader.start()
        if not self.ready.wait(45):
            self._fail("warm: QEMU не прислал ready за 45 с")
        self.boot_ms = int((time.time() - started) * 1000)
        if not self.ready_payload.get("disk"):
            self._log("warm: ready без диска (файловые задачи будут без файлов)")

    def _fail(self, message: str) -> None:
        self._write_error(message)
        self._stop()
        raise RuntimeError(message)

    def _write_error(self, message: str) -> None:
        try:
            RUNS.mkdir(parents=True, exist_ok=True)
            tail = " | ".join(self.tail[-8:])
            ERROR.write_text(f"{message}\n{tail}\n", encoding="utf-8")
        except OSError:
            pass

    def _read_loop(self) -> None:
        assert self.proc is not None and self.proc.stdout is not None
        try:
            for line in self.proc.stdout:
                line = line.rstrip("\r\n")
                if MARKER not in line:
                    if line.strip():
                        self.tail.append(line[:300])
                        if len(self.tail) > 20:
                            self.tail.pop(0)
                    continue
                payload = line.split(MARKER, 1)[1].strip()
                try:
                    data = json.loads(payload)
                except json.JSONDecodeError:
                    continue
                kind = data.get("kind")
                if kind == "ready":
                    self.ready_payload = data
                    self.ready.set()
                elif kind in ("result", "error"):
                    ident = data.get("id", "")
                    with self.lock:
                        self.responses[ident] = data
                elif kind == "result" and data.get("status") == "chat-invalid":
                    pass
        except (OSError, ValueError):
            pass
        finally:
            self.dead = True
            try:
                if self.proc and self.proc.poll() is None:
                    self.proc.kill()
            except OSError:
                pass

    def _stop(self) -> None:
        proc = self.proc
        self.proc = None
        if proc is not None and proc.poll() is None:
            try:
                proc.stdin.write(MARKER + json.dumps({"quit": True}) + "\n")
                proc.stdin.flush()
            except (OSError, ValueError):
                pass
            time.sleep(0.2)
            try:
                proc.kill()
            except OSError:
                pass
        try:
            proc.wait(timeout=5)
        except (subprocess.SubprocessError, OSError):
            pass
        self.ready.clear()
        self.dead = True

    def _ensure(self) -> None:
        if self.proc is not None and self.proc.poll() is None and self.ready.is_set() and not self.dead:
            return
        if self.proc is not None:
            self._stop()
        self._start()

    def _save_state(self, ready: bool) -> None:
        payload = {
            "ready": ready,
            "boot_ms": self.boot_ms,
            "tools": BASE_TOOLS,
            "started_at": self.started_at,
        }
        if self.proc is not None:
            payload["daemon_pid"] = os.getpid()
            payload["qemu_pid"] = self.proc.pid
            payload["port"] = self.port
            payload["token"] = self.token
        _atomic_write(STATE, json.dumps(payload, ensure_ascii=False, indent=1) + "\n")

    # ---- запросы ----
    def ask(self, request: dict) -> dict:
        ident = str(request.get("id") or f"w{os.getpid()}-{int(time.time()*1000)}")
        timeout = float(request.get("timeout_sec") or 420)
        with self.lock:
            self.responses.pop(ident, None)
        try:
            self._ensure()
        except RuntimeError as exc:
            return _outcome(OUTCOME_NOT_SENT, False, "ENSURE_FAILED", "ensure", exc, restarted=False)
        if self.proc is None or self.proc.stdin is None:
            return _outcome(OUTCOME_NOT_SENT, False, "NO_QEMU", "pre_send", "нет QEMU", restarted=False)
        payload = {
            "kind": "ask", "id": ident, "task": request.get("task", ""),
            "chat": bool(request.get("chat")), "tools": request.get("tools", []),
            "scope": request.get("scope", ""), "budget": request.get("budget", {}),
            "reasoning_effort": request.get("reasoning_effort", ""),
            "trace_id": request.get("trace_id", ""),
        }
        try:
            conn = socket.create_connection(("127.0.0.1", self.ctrl_port), timeout=5)
        except OSError as exc:
            return _outcome(OUTCOME_NOT_SENT, False, "CONNECT_FAILED", "connect", exc, restarted=False)
        line = None
        try:
            try:
                conn.settimeout(timeout)
            except (OSError, ValueError) as exc:
                return _outcome(OUTCOME_NOT_SENT, False, "SOCKET_CONFIG", "pre_send", exc, restarted=False)
            try:
                conn.sendall((json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8"))
            except (OSError, ValueError) as exc:
                # sendall may have written a prefix; this is not a proven no-op.
                return _outcome(OUTCOME_POSSIBLY_SENT, False, "SEND_ERROR", "send", exc, restarted=False)
            try:
                line = conn.makefile("r", encoding="utf-8").readline()
            except (socket.timeout, TimeoutError) as exc:
                return _outcome(OUTCOME_POSSIBLY_SENT, False, "READ_TIMEOUT", "read", exc, restarted=False)
            except (OSError, ValueError, UnicodeError) as exc:
                return _outcome(OUTCOME_POSSIBLY_SENT, False, "READ_ERROR", "read", exc, restarted=False)
        finally:
            try:
                conn.close()
            except Exception:  # noqa: BLE001
                pass
        if not line:
            return _outcome(OUTCOME_POSSIBLY_SENT, False, "EOF", "read",
                            "QEMU закрыл канал после отправки задачи", restarted=False)
        try:
            data = json.loads(line)
        except (ValueError, TypeError) as exc:
            return _outcome(OUTCOME_POSSIBLY_SENT, False, "BAD_JSON", "reply", exc, restarted=False)
        if not isinstance(data, dict):
            return _outcome(OUTCOME_POSSIBLY_SENT, False, "BAD_REPLY", "reply",
                            "ответ QEMU не объект", restarted=False)
        self.last_active = time.time()
        if data.get("kind") == "result":
            result = _outcome(OUTCOME_COMPLETED, True, "RESULT", "result", restarted=False)
            result.update(data)
            return result
        if data.get("kind") == "error":
            msg = str(data.get("error", "неизвестная ошибка"))
            return _outcome(OUTCOME_COMPLETED, False, "QEMU_ERROR", "result", msg, error=msg, restarted=False)
        return _outcome(OUTCOME_POSSIBLY_SENT, False, "UNKNOWN_RESPONSE", "reply",
                        "неизвестный ответ QEMU", restarted=False)

    def serve(self) -> int:
        RUNS.mkdir(parents=True, exist_ok=True)
        _cleanup_orphan()
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.bind(("127.0.0.1", self.port))
        except OSError:
            return 0  # уже есть живой демон
        sock.listen(8)
        sock.settimeout(0.5)
        try:
            self._start()
            self._save_state(True)
            _log(f"daemon готов: qemu_pid={self.proc.pid}, boot_ms={self.boot_ms}")
            while True:
                try:
                    conn, _ = sock.accept()
                except socket.timeout:
                    if time.time() - self.last_active > IDLE_SEC:
                        _log("daemon idle — останов QEMU и выход")
                        break
                    continue
                with conn:
                    try:
                        conn.settimeout(30)
                        line = conn.makefile("r", encoding="utf-8").readline()
                        if not line:
                            continue
                        request = json.loads(line)
                        if request.get("token") != self.token:
                            reply = {"ok": False, "error": "неверный токен"}
                        elif request.get("cmd") == "ping":
                            reply = {"ok": True, "ready": True, "boot_ms": self.boot_ms,
                                     "tools": BASE_TOOLS, "daemon_pid": os.getpid(),
                                     "qemu_pid": self.proc.pid if self.proc else None}
                        elif request.get("cmd") == "stop":
                            reply = {"ok": True}
                            conn.sendall((json.dumps(reply) + "\n").encode("utf-8"))
                            break
                        elif request.get("cmd") == "ask":
                            reply = self.ask(request)
                        else:
                            reply = {"ok": False, "error": "неизвестная команда"}
                        conn.sendall((json.dumps(reply, ensure_ascii=False) + "\n").encode("utf-8"))
                        if request.get("cmd") == "ask":
                            # T-254: exit only on the structured uncertain-delivery outcome,
                            # never by searching free-text error markers.
                            if reply.get("outcome") == OUTCOME_POSSIBLY_SENT:
                                break
                            self.last_active = time.time()
                    except (OSError, ValueError) as exc:
                        try:
                            conn.sendall((json.dumps({"ok": False, "error": str(exc)}) + "\n").encode("utf-8"))
                        except OSError:
                            pass
        finally:
            self._stop()
            try:
                STATE.unlink(missing_ok=True)
            except OSError:
                pass
            sock.close()
        return 0


# ---------------- клиент ----------------
def _connect_outcome(request: dict, timeout: float = 20.0) -> dict:
    state = _read_state()
    if not state or not state.get("ready"):
        return {"outcome": OUTCOME_NOT_SENT, "reply": None,
                "reason": _reason("STATE_UNAVAILABLE", "pre_send", "warm state not ready")}
    payload = dict(request)
    payload["token"] = state.get("token", "")
    port = int(state.get("port", PORT))
    try:
        sock = socket.create_connection(("127.0.0.1", port), timeout=3)
    except OSError as exc:
        return {"outcome": OUTCOME_NOT_SENT, "reply": None,
                "reason": _reason("CONNECT_FAILED", "connect", exc)}
    line = None
    try:
        try:
            sock.settimeout(timeout)
        except (OSError, ValueError) as exc:
            return {"outcome": OUTCOME_NOT_SENT, "reply": None,
                    "reason": _reason("SOCKET_CONFIG", "pre_send", exc)}
        try:
            sock.sendall((json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8"))
        except (OSError, ValueError) as exc:
            return {"outcome": OUTCOME_POSSIBLY_SENT, "reply": None,
                    "reason": _reason("SEND_ERROR", "send", exc)}
        try:
            line = sock.makefile("r", encoding="utf-8").readline()
        except (socket.timeout, TimeoutError) as exc:
            return {"outcome": OUTCOME_POSSIBLY_SENT, "reply": None,
                    "reason": _reason("READ_TIMEOUT", "read", exc)}
        except (OSError, ValueError, UnicodeError) as exc:
            return {"outcome": OUTCOME_POSSIBLY_SENT, "reply": None,
                    "reason": _reason("READ_ERROR", "read", exc)}
    finally:
        try:
            sock.close()
        except Exception:  # noqa: BLE001
            pass
    if not line:
        return {"outcome": OUTCOME_POSSIBLY_SENT, "reply": None,
                "reason": _reason("EOF", "read", "daemon closed connection after request")}
    try:
        reply = json.loads(line)
    except (ValueError, TypeError) as exc:
        return {"outcome": OUTCOME_POSSIBLY_SENT, "reply": None,
                "reason": _reason("BAD_JSON", "reply", exc)}
    if not isinstance(reply, dict):
        return {"outcome": OUTCOME_POSSIBLY_SENT, "reply": None,
                "reason": _reason("BAD_REPLY", "reply", "daemon reply is not an object")}
    return {"outcome": OUTCOME_COMPLETED, "reply": reply,
            "reason": _reason("REPLY", "reply")}


def _connect(request: dict, timeout: float = 20.0) -> dict | None:
    """Compatibility wrapper for ping/stop: only a completed reply is usable."""
    result = _connect_outcome(request, timeout)
    if result.get("outcome") == OUTCOME_COMPLETED and isinstance(result.get("reply"), dict):
        return result["reply"]
    return None


def _spawn_daemon() -> None:
    flags = DETACHED | NO_WINDOW | (0x01000000 if IS_WINDOWS else 0)  # CREATE_BREAKAWAY_FROM_JOB
    try:
        subprocess.Popen(
            [sys.executable, str(DAEMON), "--daemon"],
            cwd=str(ROOT), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, creationflags=flags, close_fds=True,
        )
    except OSError:
        subprocess.Popen(
            [sys.executable, str(DAEMON), "--daemon"],
            cwd=str(ROOT), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, creationflags=(DETACHED | NO_WINDOW) if IS_WINDOWS else 0,
            close_fds=True,
        )


def ensure_daemon(wait_sec: float = 60.0) -> dict | None:
    ping = _connect({"cmd": "ping"}, timeout=10)
    if ping and ping.get("ok"):
        return ping
    _spawn_daemon()
    deadline = time.time() + wait_sec
    while time.time() < deadline:
        time.sleep(0.25)
        state = _read_state()
        if state and state.get("ready") and state.get("daemon_pid"):
            ping = _connect({"cmd": "ping"}, timeout=10)
            if ping and ping.get("ok"):
                return ping
    return None


def client_ask(criteria_path: Path, out_path: Path, seconds: float) -> int:
    try:
        criteria = json.loads(criteria_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"warm: критерий не читается: {exc}")
        return 10
    task = os.environ.get("HS_TASK", "") or str(criteria.get("task", ""))
    if not task.strip():
        print("warm: пустая задача")
        return 10
    if criteria.get("host_run") or criteria.get("host_session"):
        print("warm: критерий требует host_run/host_session — тёплый путь не подменяет хостовое свидетельство")
        return 10
    tools = [str(item) for item in (criteria.get("tools") or [])]
    if not criteria.get("chat") and not tools:
        print("warm: критерий без tools и без chat — холодный путь")
        return 10
    budget = {
        "steps": int(criteria.get("max_steps") or 8),
        "seconds": float(seconds or 420),
        "allowance": float(criteria.get("max_allowance") if criteria.get("max_allowance") is not None else 0.05),
    }
    request = {
        "cmd": "ask", "id": f"c{os.getpid()}-{int(time.time()*1000)}",
        "task": task, "chat": bool(criteria.get("chat")), "tools": tools,
        "scope": criteria.get("scope", ""), "budget": budget,
        "reasoning_effort": str(criteria.get("reasoning_effort")
                                 or os.environ.get("HS_REASONING_EFFORT") or ""),
        "trace_id": os.environ.get("HERNESS_TRACE_ID", ""),
        "timeout_sec": float(seconds or 420) + 30.0,
    }
    ensure_started = time.time()
    ping = ensure_daemon()
    ensure_ms = int((time.time() - ensure_started) * 1000)
    try:
        try:
            from bin import herness_logs as _logs  # noqa: PLC0415
        except Exception:  # noqa: BLE001
            import herness_logs as _logs  # noqa: PLC0415
        boot_ms = None
        try:
            boot_ms = _read_state().get("boot_ms")
        except Exception:  # noqa: BLE001
            pass
        _logs.emit(component="warm", kind="warm", event="warm.ensure", msg="warm ensure",
                   boundary="host->qemu", outcome="ok" if ping else "error",
                   error_code=None if ping else "WARM_BOOT_TIMEOUT",
                   duration_ms=float(ensure_ms), trace_id=os.environ.get("HERNESS_TRACE_ID") or None,
                   run_id=os.environ.get("HERNESS_RUN_ID") or None,
                   attrs={"boot_ms": boot_ms} if isinstance(boot_ms, (int, float)) else {},
                   start_indexer=False)
        if ping and isinstance(boot_ms, (int, float)) and ensure_ms >= 1500:
            _logs.emit(component="warm", kind="warm", event="warm.boot", msg="warm boot",
                       boundary="host->qemu", duration_ms=float(boot_ms),
                       trace_id=os.environ.get("HERNESS_TRACE_ID") or None,
                       run_id=os.environ.get("HERNESS_RUN_ID") or None,
                       attrs={"boot_ms": boot_ms}, start_indexer=False)
    except Exception:  # noqa: BLE001
        pass
    if not ping:
        error = ""
        try:
            error = ERROR.read_text(encoding="utf-8").strip()[:400]
        except OSError:
            pass
        print("warm: тёплая комната недоступна (холодный fallback)" + (f": {error}" if error else ""))
        return 10
    client_result = _connect_outcome(request, timeout=float(seconds or 420) + 40.0)
    client_outcome = client_result.get("outcome")
    client_reason = client_result.get("reason") or {}
    if client_outcome == OUTCOME_NOT_SENT:
        print(f"warm: outcome=not_sent reason={client_reason.get('code', 'UNKNOWN')} "
              f"detail={client_reason.get('detail', '')} (холодный fallback)")
        return 10
    if client_outcome != OUTCOME_COMPLETED:
        print(f"warm: outcome=possibly_sent reason={client_reason.get('code', 'UNKNOWN')} "
              f"detail={client_reason.get('detail', '')} (ретрай запрещён)")
        return 11
    reply = client_result.get("reply")
    if not isinstance(reply, dict):
        print("warm: outcome=possibly_sent reason=BAD_REPLY (ретрай запрещён)")
        return 11
    reply_outcome = reply.get("outcome")
    reply_reason = reply.get("reason") if isinstance(reply.get("reason"), dict) else {}
    if reply_outcome == OUTCOME_NOT_SENT:
        print(f"warm: outcome=not_sent reason={reply_reason.get('code', 'UNKNOWN')} "
              f"detail={reply_reason.get('detail', '')} (холодный fallback)")
        return 10
    if reply_outcome != OUTCOME_COMPLETED:
        print(f"warm: outcome=possibly_sent reason={reply_reason.get('code', 'UNKNOWN_OUTCOME')} "
              f"detail={reply_reason.get('detail', '')} (ретрай запрещён)")
        return 11
    if not reply.get("ok"):
        code = reply_reason.get("code", "DAEMON_ERROR")
        print(f"warm: outcome=completed reason={code} "
              f"detail={reply_reason.get('detail', reply.get('error', ''))} (ретрай запрещён)")
        return 11
    try:
        journal = bytes.fromhex(str(reply.get("journal_hex", "")))
    except (ValueError, TypeError):
        print("warm: outcome=completed reason=BAD_JOURNAL (ретрай запрещён)")
        return 11
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(journal)
    except OSError as exc:
        print(f"warm: outcome=completed reason=JOURNAL_SAVE_FAILED detail={exc} (ретрай запрещён)")
        return 11
    print(f"warm: outcome=completed reason=RESULT detail={reply_reason.get('code', 'RESULT')}")
    print(f"warm: готово, журнал {len(journal)} байт, статус {reply.get('status')}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--daemon", action="store_true")
    parser.add_argument("--handshake", action="store_true")
    parser.add_argument("--prestart", action="store_true")
    parser.add_argument("--stop", action="store_true")
    parser.add_argument("--ask", action="store_true")
    parser.add_argument("--criteria", default="")
    parser.add_argument("--out", default="")
    parser.add_argument("--seconds", type=float, default=420.0)
    args = parser.parse_args()
    if args.daemon:
        return WarmRoom().serve()
    if args.stop:
        reply = _connect({"cmd": "stop"}, timeout=10)
        ok = bool(reply and reply.get("ok"))
        hard = False
        if not ok:
            # BUG-015: демон мог умереть/зависнуть, а QEMU — держать acc.img; добиваем по state.
            state = _read_state()
            if state:
                for key in ("daemon_pid", "qemu_pid"):
                    try:
                        os.kill(int(state.get(key) or 0), 9)
                        hard = True
                    except (OSError, ValueError, TypeError):
                        pass
                try:
                    STATE.unlink(missing_ok=True)
                except OSError:
                    pass
        print(json.dumps({"ok": ok or hard, "hard": hard}, ensure_ascii=False))
        return 0
    if args.prestart:
        ping = ensure_daemon()
        if not ping:
            error = ""
            try:
                error = ERROR.read_text(encoding="utf-8").strip()[:400]
            except OSError:
                pass
            print(json.dumps({"ok": False, "error": error or "warm daemon unavailable"},
                             ensure_ascii=False))
            return 1
        print(json.dumps({"ok": True, "ready": True, "boot_ms": ping.get("boot_ms"),
                          "daemon_pid": ping.get("daemon_pid"),
                          "qemu_pid": ping.get("qemu_pid")}, ensure_ascii=False))
        return 0
    if args.handshake:
        started = time.time()
        ping = ensure_daemon()
        if not ping:
            error = ""
            try:
                error = ERROR.read_text(encoding="utf-8").strip()[:400]
            except OSError:
                pass
            print(json.dumps({"ok": False, "error": error or "warm daemon unavailable"}, ensure_ascii=False))
            return 1
        print(json.dumps({
            "ok": True, "boot_ms": ping.get("boot_ms"), "tools": ping.get("tools"),
            "daemon_pid": ping.get("daemon_pid"), "qemu_pid": ping.get("qemu_pid"),
            "handshake_ms": int((time.time() - started) * 1000),
        }, ensure_ascii=False))
        if args.stop:
            reply = _connect({"cmd": "stop"}, timeout=10)
            return 0 if reply and reply.get("ok") else 0
        return 0
    if args.ask:
        if not args.criteria or not args.out:
            print("warm: нужны --criteria и --out")
            return 10
        return client_ask(Path(args.criteria), Path(args.out), args.seconds)
    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
