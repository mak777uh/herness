"""T-254 (audit 17.12-3 P0): warm send outcome state machine and no-retry controls."""
from __future__ import annotations

import contextlib
import io
import json
import os
import socket
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from bin import warm_room as w

CASES = []


def check(name, ok, detail=""):
    CASES.append((name, bool(ok), detail))


class FakeSock:
    def __init__(self, read_data=None, read_exc=None, send_exc=None, partial=0, counter=None):
        self.read_data = read_data
        self.read_exc = read_exc
        self.send_exc = send_exc
        self.partial = partial
        self.counter = counter
        self.sent = b""
        self.timeout = None
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.closed = True
        return False

    def settimeout(self, timeout):
        self.timeout = timeout

    def sendall(self, data):
        if self.counter is not None:
            self.counter["exec"] = self.counter.get("exec", 0) + 1
            self.counter["attempts"] = self.counter.get("attempts", 0) + 1
        if self.partial:
            self.sent += data[:self.partial]
            raise (self.send_exc or ConnectionResetError("partial write"))
        if self.send_exc is not None:
            raise self.send_exc
        self.sent += data

    def makefile(self, *a, **kw):
        return FakeFile(self)


class FakeFile:
    def __init__(self, sock):
        self.sock = sock

    def readline(self):
        if self.sock.read_exc is not None:
            raise self.sock.read_exc
        return self.sock.read_data if self.sock.read_data is not None else ""


class FakeRoom(w.WarmRoom):
    def __init__(self):
        super().__init__()
        self.proc = SimpleNamespace(stdin=object())

    def _ensure(self):
        return None


def room_outcome(sock, counter=None):
    room = FakeRoom()
    old = w.socket.create_connection
    w.socket.create_connection = lambda *a, **k: sock
    try:
        return room.ask({"id": "t254", "task": "счёт", "timeout_sec": 1})
    finally:
        w.socket.create_connection = old


def client_outcome(sock, counter=None):
    old_state, old_conn = w._read_state, w.socket.create_connection
    w._read_state = lambda: {"ready": True, "token": "tok", "port": 8796}
    w.socket.create_connection = lambda *a, **k: sock
    try:
        return w._connect_outcome({"cmd": "ask", "id": "t254"}, timeout=1)
    finally:
        w._read_state, w.socket.create_connection = old_state, old_conn


def client_ask_case(monkey_result, count, out_is_dir=False, reply_count=None):
    old_ensure, old_connect = w.ensure_daemon, w._connect_outcome
    old_task = os.environ.get("HS_TASK")
    os.environ["HS_TASK"] = "счёт"
    calls = {"n": 0}

    def fake_connect(*a, **k):
        calls["n"] += 1
        if callable(monkey_result):
            return monkey_result()
        return monkey_result

    w.ensure_daemon = lambda *a, **k: {"ok": True}
    w._connect_outcome = fake_connect
    try:
        with tempfile.TemporaryDirectory() as td:
            crit = Path(td) / "criteria.json"
            crit.write_text(json.dumps({"task": "счёт", "chat": True, "tools": []}), encoding="utf-8")
            out = Path(td) / "journal.bin"
            if out_is_dir:
                out.mkdir()
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                code = w.client_ask(crit, out, 1)
            return code, buf.getvalue(), calls["n"], out.read_bytes() if out.is_file() else None
    finally:
        w.ensure_daemon, w._connect_outcome = old_ensure, old_connect
        if old_task is None:
            os.environ.pop("HS_TASK", None)
        else:
            os.environ["HS_TASK"] = old_task


def main() -> int:
    names = ("OUTCOME_NOT_SENT", "OUTCOME_POSSIBLY_SENT", "OUTCOME_COMPLETED")
    have = all(hasattr(w, n) for n in names) and hasattr(w, "_connect_outcome")
    check("state constants and structured _connect_outcome exist", have, str([hasattr(w, n) for n in names]))
    if not have:
        for name, ok, detail in CASES:
            print(f"[{'ok' if ok else 'FAIL'}] {name} {detail}")
        print(f"T-254 send-outcome: 0/{len(CASES)} ok (RED: old code has no outcome API)")
        return 1
    check("states are exact names", (w.OUTCOME_NOT_SENT, w.OUTCOME_POSSIBLY_SENT, w.OUTCOME_COMPLETED) == ("not_sent", "possibly_sent", "completed"))

    # ---- daemon -> QEMU (WarmRoom.ask) with fake executor counter ----
    c = {"exec": 0}; s = FakeSock(send_exc=ConnectionRefusedError("refused"), counter=c)
    old = w.socket.create_connection
    w.socket.create_connection = lambda *a, **k: (_ for _ in ()).throw(ConnectionRefusedError("refused"))
    try:
        r = FakeRoom().ask({"id": "1", "task": "x", "timeout_sec": 1})
    finally:
        w.socket.create_connection = old
    check("daemon ask: pre-send connect refuse -> not_sent, executor 0", r.get("outcome") == "not_sent" and c["exec"] == 0 and isinstance(r.get("reason"), dict), str(r))

    c = {"exec": 0}; r = room_outcome(FakeSock(partial=8, send_exc=BrokenPipeError("partial"), counter=c), c)
    check("daemon ask: partial write -> possibly_sent SEND_ERROR, executor 1", r.get("outcome") == "possibly_sent" and r.get("reason", {}).get("code") == "SEND_ERROR" and c["exec"] == 1, str(r))
    c = {"exec": 0}; r = room_outcome(FakeSock(read_exc=socket.timeout("read timeout"), counter=c), c)
    check("daemon ask: read timeout after send -> possibly_sent READ_TIMEOUT, executor 1", r.get("outcome") == "possibly_sent" and r.get("reason", {}).get("code") == "READ_TIMEOUT" and c["exec"] == 1, str(r))
    c = {"exec": 0}; r = room_outcome(FakeSock(read_data="", counter=c), c)
    check("daemon ask: EOF after send -> possibly_sent EOF, executor 1", r.get("outcome") == "possibly_sent" and r.get("reason", {}).get("code") == "EOF" and c["exec"] == 1, str(r))
    c = {"exec": 0}; r = room_outcome(FakeSock(read_data="{bad json", counter=c), c)
    check("daemon ask: bad JSON after send -> possibly_sent BAD_JSON, executor 1", r.get("outcome") == "possibly_sent" and r.get("reason", {}).get("code") == "BAD_JSON" and c["exec"] == 1, str(r))
    c = {"exec": 0}; r = room_outcome(FakeSock(read_data=json.dumps({"kind": "result", "answer": "ok"}) + "\n", counter=c), c)
    check("daemon ask: completed result -> completed, executor 1", r.get("outcome") == "completed" and r.get("ok") is True and c["exec"] == 1, str(r))
    c = {"exec": 0}; r = room_outcome(FakeSock(read_data=json.dumps({"kind": "error", "error": "definitive"}) + "\n", counter=c), c)
    check("daemon ask: definitive error reply -> completed (no retry), executor 1", r.get("outcome") == "completed" and r.get("ok") is False and c["exec"] == 1, str(r))

    # ---- client -> daemon (_connect_outcome) ----
    old_state, old_conn = w._read_state, w.socket.create_connection
    w._read_state = lambda: {"ready": True, "token": "tok", "port": 8796}
    w.socket.create_connection = lambda *a, **k: (_ for _ in ()).throw(ConnectionRefusedError("refused"))
    try:
        r = w._connect_outcome({"cmd": "ask"}, timeout=1)
    finally:
        w._read_state, w.socket.create_connection = old_state, old_conn
    check("client connect: pre-send refuse -> not_sent, executor 0", r.get("outcome") == "not_sent" and isinstance(r.get("reason"), dict), str(r))
    c = {"exec": 0}; r = client_outcome(FakeSock(partial=4, send_exc=BrokenPipeError("partial"), counter=c), c)
    check("client connect: partial write -> possibly_sent SEND_ERROR, executor 1", r.get("outcome") == "possibly_sent" and r.get("reason", {}).get("code") == "SEND_ERROR" and c["exec"] == 1, str(r))
    c = {"exec": 0}; r = client_outcome(FakeSock(read_exc=socket.timeout("read timeout"), counter=c), c)
    check("client connect: read timeout after send -> possibly_sent READ_TIMEOUT, executor 1", r.get("outcome") == "possibly_sent" and r.get("reason", {}).get("code") == "READ_TIMEOUT" and c["exec"] == 1, str(r))
    c = {"exec": 0}; r = client_outcome(FakeSock(read_data="", counter=c), c)
    check("client connect: EOF (demo lost after execution) -> possibly_sent EOF, executor 1", r.get("outcome") == "possibly_sent" and r.get("reason", {}).get("code") == "EOF" and c["exec"] == 1, str(r))
    c = {"exec": 0}; r = client_outcome(FakeSock(read_data="not-json\n", counter=c), c)
    check("client connect: bad JSON -> possibly_sent BAD_JSON, executor 1", r.get("outcome") == "possibly_sent" and r.get("reason", {}).get("code") == "BAD_JSON" and c["exec"] == 1, str(r))
    c = {"exec": 0}; r = client_outcome(FakeSock(read_data=json.dumps({"ok": True, "outcome": "completed", "journal_hex": "00"}) + "\n", counter=c), c)
    check("client connect: completed reply -> completed, executor 1", r.get("outcome") == "completed" and r.get("reply", {}).get("ok") is True and c["exec"] == 1, str(r))

    # ---- client_ask mapping/fallback policy + journal error ----
    c = {"exec": 0}
    code, out, n, _ = client_ask_case({"outcome": "not_sent", "reason": {"code": "CONNECT_FAILED", "stage": "connect"}}, c)
    check("client_ask: proven not_sent -> code 10 (fallback allowed)", code == 10 and "outcome=not_sent" in out, f"code={code} out={out!r}")
    for label, res, expect in [
        ("possibly_sent EOF", {"outcome": "possibly_sent", "reason": {"code": "EOF", "stage": "read"}}, 11),
        ("possibly_sent READ_TIMEOUT", {"outcome": "possibly_sent", "reason": {"code": "READ_TIMEOUT", "stage": "read"}}, 11),
        ("possibly_sent BAD_JSON", {"outcome": "possibly_sent", "reason": {"code": "BAD_JSON", "stage": "reply"}}, 11),
        ("missing outcome reply", {"outcome": "", "reason": {}}, 11),
    ]:
        code, out, n, _ = client_ask_case(res, c)
        check(f"client_ask: {label} -> code 11, no retry", code == expect and n == 1 and "outcome=possibly_sent" in out, f"code={code} n={n} out={out!r}")
    code, out, n, _ = client_ask_case({"outcome": "not_sent", "reason": {"code": "CONNECT_FAILED", "stage": "connect"}}, c)
    code, out, n, data = client_ask_case({"outcome": "completed", "reason": {"code": "REPLY", "stage": "reply"}, "reply": {"ok": True, "outcome": "completed", "reason": {"code": "RESULT", "stage": "result"}, "status": "PASS", "journal_hex": b"journal".hex()}}, c)
    check("client_ask: completed ok -> code 0, journal written, no retry", code == 0 and data == b"journal" and n == 1, f"code={code} n={n} data={data!r}")
    code, out, n, _ = client_ask_case({"outcome": "completed", "reason": {"code": "REPLY", "stage": "reply"}, "reply": {"ok": True, "outcome": "completed", "reason": {"code": "RESULT", "stage": "result"}, "status": "PASS", "journal_hex": b"journal".hex()}}, c, out_is_dir=True)
    check("client_ask: journal save error after completion -> code 11, no retry", code == 11 and n == 1 and "JOURNAL_SAVE_FAILED" in out, f"code={code} n={n} out={out!r}")
    code, out, n, _ = client_ask_case({"outcome": "completed", "reason": {"code": "REPLY", "stage": "reply"}, "reply": {"ok": False, "outcome": "completed", "reason": {"code": "QEMU_ERROR", "stage": "result"}, "error": "definitive"}}, c)
    check("client_ask: completed error reply -> code 11, no retry", code == 11 and n == 1, f"code={code} n={n} out={out!r}")

    # ---- PowerShell fallback allowlist ----
    ps = (Path(__file__).resolve().parents[1] / "core-rs" / "accept-run.ps1").read_text(encoding="utf-8")
    check("PowerShell fallback only explicit warmCode 10 allowlist", "elseif ($warmCode -eq 10)" in ps and "elseif ($warmCode -eq 11)" not in ps and "warmCode 10 (или иной)" not in ps, "accept-run allowlist")
    warm_src = (Path(__file__).resolve().parents[1] / "bin" / "warm_room.py").read_text(encoding="utf-8")
    check("daemon exit uses structured possibly_sent, no error-string marker search",
          "lost_after_send" not in warm_src and 'reply.get("outcome") == OUTCOME_POSSIBLY_SENT' in warm_src, "warm serve exit")
    room = (Path(__file__).resolve().parents[1] / "bin" / "room_ui.py").read_text(encoding="utf-8")
    check("room_ui separates UNKNOWN code from explanation", "parse_accept_status" in room and '"verdict_reason"' in room, "room_ui parser")
    from bin import room_ui as rui
    verdict, reason = rui.parse_accept_status('итог: UNKNOWN\nпричина: {"code":"WARM_SEND_UNKNOWN","stage":"warm_ask","retry":false}\n')
    check("room_ui parser: UNKNOWN code separated from structured reason", verdict == "UNKNOWN" and reason == {"code": "WARM_SEND_UNKNOWN", "stage": "warm_ask", "retry": False}, f"{verdict!r} {reason!r}")
    verdict, reason = rui.parse_accept_status("итог: UNKNOWN (тёплая комната: ретрай запрещён)\n")
    check("room_ui parser: legacy UNKNOWN (description) yields code UNKNOWN", verdict == "UNKNOWN" and reason and reason.get("code") == "UNKNOWN", f"{verdict!r} {reason!r}")

    failed = sum(1 for _, ok, _ in CASES if not ok)
    for name, ok, detail in CASES:
        print(f"[{'ok' if ok else 'FAIL'}] {name}" + (f" :: {detail}" if not ok and detail else ""))
    print(f"T-254 send-outcome: {len(CASES) - failed}/{len(CASES)} ok")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
