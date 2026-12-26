#!/usr/bin/env python
"""av_desktop — контур управления скрытым Win32 desktop (hidden-desktop agent, tier-A/B/C).

R2-3 из docs/nexus/AV-HIDDEN-DESKTOP-RESEARCH-R0.md: единственный рабочий
«невидимый» контур на этом хосте — CreateDesktop("herness") + процессы с
lpDesktop. Действия: UIA-паттерны (native ~10-26 мс), CDP (web ~2-70 мс,
trusted Input.dispatchMouseEvent), PrintWindow->PNG как пиксель-верификация.
SendInput на hidden desktop не достаёт — tier-B там недоступен by design.

Воркер — lab/demo/hd_agent.py (тёплый персистентный процесс на hidden
desktop, JSONL-протокол cmd/resp). Этот модуль — клиент/контроллер:
поднимает desktop+worker при необходимости и даёт типизированные вызовы.

CLI:
    python -B tools/av_desktop.py status
    python -B tools/av_desktop.py spawn
    python -B tools/av_desktop.py stop
    python -B tools/av_desktop.py ping
    python -B tools/av_desktop.py windows [--json]
    python -B tools/av_desktop.py tree --match X | --hwnd N [--json]
    python -B tools/av_desktop.py find --aid ID | --name TEXT [--match X|--hwnd N]
    python -B tools/av_desktop.py invoke|setvalue|toggle ... (как find + поля)
    python -B tools/av_desktop.py shot --match X --out PATH
    python -B tools/av_desktop.py cdp-targets|cdp-eval|cdp-fill|cdp-click|cdp-verify
    python -B tools/av_desktop.py bench [--n 20] [--match X --aid ID]

Ответ воркера: {ok, verdict: PASS|FAIL|UNKNOWN|EXECUTED, ms, data|error}.
EXECUTED ≠ PASS: действие запрошено, вердикт даёт независимый read-back
(cdpreverify/DOM, повторный tree, shot+OCR) — обязанность вызывающего.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wt
import importlib.util
import json
import os
import statistics
import subprocess
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / "lab" / "demo" / "hd_agent.py"
STATE_DIR = ROOT / "lab" / "demo"  # рядом с hd_agent.py; runtime-файлы в .gitignore
DESKTOP = "herness"
GENERIC_ALL = 0x10000000

u32 = ctypes.windll.user32
k32 = ctypes.windll.kernel32


class SI(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("lpReserved", wt.LPWSTR),
                ("lpDesktop", wt.LPWSTR), ("lpTitle", wt.LPWSTR),
                ("dwX", wt.DWORD), ("dwY", wt.DWORD),
                ("dwXSize", wt.DWORD), ("dwYSize", wt.DWORD),
                ("dwXCountChars", wt.DWORD), ("dwYCountChars", wt.DWORD),
                ("dwFillAttribute", wt.DWORD), ("dwFlags", wt.DWORD),
                ("wShowWindow", wt.WORD), ("cbReserved2", wt.WORD),
                ("lpReserved2", ctypes.c_void_p), ("hStdInput", wt.HANDLE),
                ("hStdOutput", wt.HANDLE), ("hStdError", wt.HANDLE)]


class PI(ctypes.Structure):
    _fields_ = [("hProcess", wt.HANDLE), ("hThread", wt.HANDLE),
                ("dwProcessId", wt.DWORD), ("dwThreadId", wt.DWORD)]


def _paths(state_dir: Path) -> dict:
    return {"cmd": state_dir / "cmd.jsonl",
            "resp": state_dir / "resp.jsonl",
            "done": state_dir / "done"}


def desktop_open(name: str = DESKTOP) -> int:
    """Создать или открыть скрытый desktop. Возвращает HANDLE или 0."""
    h = u32.CreateDesktopW(name, None, None, 0, GENERIC_ALL, None)
    if not h:
        h = u32.OpenDesktopW(name, 0, False, GENERIC_ALL)
    return int(h) if h else 0


def _worker_python() -> str:
    env = os.environ.get("HD_AGENT_PYTHON") or os.environ.get("HERNESS_HD_PYTHON")
    if env:
        return env
    try:
        if importlib.util.find_spec("comtypes") and importlib.util.find_spec("websocket"):
            return sys.executable
    except Exception:
        pass
    for rel in ("AppData/Local/Programs/Python/Python313/python.exe",
                "AppData/Local/Programs/Python/Python312/python.exe",
                "AppData/Local/Programs/Python/Python311/python.exe"):
        p = Path.home() / rel
        if p.exists():
            return str(p)
    return sys.executable


def spawn_worker(state_dir: Path | None = None,
                 agent: Path | None = None) -> dict:
    """Запустить hd_agent.py на hidden desktop (detached)."""
    state_dir = state_dir or STATE_DIR
    agent = agent or AGENT
    pyexe = _worker_python()
    state_dir.mkdir(parents=True, exist_ok=True)
    p = _paths(state_dir)
    import secrets
    token = secrets.token_hex(32)
    (state_dir / "hd_token").write_text(token, encoding="utf-8")
    for f in (p["cmd"], p["resp"], p["done"],
              state_dir / "hd_agent_port"):
        if f.exists():
            f.unlink()
    hdesk = desktop_open()
    if not hdesk:
        return {"ok": False, "verdict": "FAIL", "error": "no desktop handle"}
    si = SI()
    si.cb = ctypes.sizeof(SI)
    si.lpDesktop = f"WinSta0\\{DESKTOP}"
    pi = PI()
    cmdline = (f'"{pyexe}" -B "{agent}" '
               f'"{p["cmd"]}" "{p["resp"]}" "{p["done"]}"')
    ok = k32.CreateProcessW(None, cmdline, None, None, False, 0, None,
                            None, ctypes.byref(si), ctypes.byref(pi))
    return {"ok": bool(ok), "verdict": "PASS" if ok else "FAIL",
            "pid": int(pi.dwProcessId) if ok else 0,
            "desktop": DESKTOP}


class HiddenDesktop:
    """Клиент тёплого воркера. Один экземпляр = одна сессия команд."""

    def __init__(self, state_dir: Path | None = None,
                 agent: Path | None = None, desktop: str = DESKTOP,
                 auto_spawn: bool = True, timeout: float = 30.0):
        self.state_dir = state_dir or STATE_DIR
        self.agent = agent or AGENT
        self.desktop = desktop
        self.timeout = timeout
        self._p = _paths(self.state_dir)
        if auto_spawn:
            self.ensure()

    # ---------- lifecycle ----------
    def ensure(self) -> dict:
        r = self.ping(timeout=5)
        if r.get("ok"):
            return {"ok": True, "verdict": "PASS", "data": {"uptime": r["data"].get("uptime")}}
        return spawn_worker(self.state_dir, self.agent)

    def stop(self) -> dict:
        self._p["done"].touch(exist_ok=True)
        return {"ok": True, "verdict": "EXECUTED"}

    def status(self) -> dict:
        return {"desktop_handle": desktop_open(self.desktop),
                "cmd_exists": self._p["cmd"].exists(),
                "resp_exists": self._p["resp"].exists(),
                "done": self._p["done"].exists(),
                "agent": str(self.agent),
                "state_dir": str(self.state_dir)}

    # ---------- transport ----------
    def _sock_cmd(self, payload: dict, cid: str,
                  timeout: float) -> dict | None:
        """TCP JSON-line транспорт к hd_agent (127.0.0.1:47831).
        Один conn на команду; None = сокет недоступен (fallback на файлы)."""
        import socket as _sk
        port_file = self.state_dir / "hd_agent_port"
        try:
            port = int(port_file.read_text().strip())
        except (OSError, ValueError):
            return None  # этот worker сокета не слушает — файловый путь
        try:
            s = _sk.create_connection(("127.0.0.1", port),
                                      timeout=min(1.0, timeout))
        except OSError:
            return None
        try:
            s.settimeout(timeout)
            s.sendall(json.dumps(payload, ensure_ascii=False).encode("utf-8")
                      + b"\n")
            buf = b""
            t0 = time.perf_counter()
            while time.perf_counter() - t0 < timeout:
                chunk = s.recv(262144)
                if not chunk:
                    break
                buf += chunk
                while b"\n" in buf:
                    raw, buf = buf.split(b"\n", 1)
                    try:
                        r = json.loads(raw)
                    except Exception:
                        continue
                    if r.get("id") == cid:
                        r["rtt_ms"] = round(
                            (time.perf_counter() - t0) * 1000, 1)
                        return r
            return {"ok": False, "verdict": "UNKNOWN",
                    "error": "socket timeout", "op": payload.get("op")}
        except OSError:
            return {"ok": False, "verdict": "UNKNOWN",
                    "error": "socket error", "op": payload.get("op")}
        finally:
            try:
                s.close()
            except Exception:
                pass

    def cmd(self, op: str, timeout: float | None = None, **fields) -> dict:
        payload = {"op": op, **{k: v for k, v in fields.items() if v is not None}}
        # token auth (T2.1)
        tf = self.state_dir / "hd_token"
        if tf.exists():
            payload["token"] = tf.read_text(encoding="utf-8").strip()
        cid = uuid.uuid4().hex[:8]
        payload["id"] = cid
        limit = timeout or self.timeout
        r = self._sock_cmd(payload, cid, min(limit, 30.0))
        if r is not None:
            return r
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self._p["cmd"].touch(exist_ok=True)
        pos = self._p["resp"].stat().st_size if self._p["resp"].exists() else 0
        with self._p["cmd"].open("a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
        t0 = time.perf_counter()
        limit = timeout or self.timeout
        while time.perf_counter() - t0 < limit:
            time.sleep(0.005)
            if self._p["resp"].exists() and self._p["resp"].stat().st_size > pos:
                with self._p["resp"].open(encoding="utf-8",
                                          errors="replace") as f:
                    f.seek(pos)
                    for line in f:
                        try:
                            r = json.loads(line)
                        except Exception:
                            continue
                        if r.get("id") == cid:
                            r["rtt_ms"] = round((time.perf_counter() - t0) * 1000, 1)
                            return r
        return {"ok": False, "verdict": "UNKNOWN", "error": "timeout",
                "op": op}

    # ---------- typed ops ----------
    def ping(self, timeout: float = 5) -> dict:
        return self.cmd("ping", timeout=timeout)

    def windows(self) -> dict:
        return self.cmd("windows")

    def tree(self, match: str | None = None, hwnd: int | None = None) -> dict:
        return self.cmd("uia_tree", match=match, hwnd=hwnd)

    def find(self, aid: str | None = None, name: str | None = None,
             match: str | None = None, hwnd: int | None = None) -> dict:
        return self.cmd("uia_find", aid=aid, name=name, match=match, hwnd=hwnd)

    def invoke(self, aid=None, name=None, match=None, hwnd=None,
               x=None, y=None, role=None) -> dict:
        return self.cmd("invoke", aid=aid, name=name, match=match,
                        hwnd=hwnd, x=x, y=y, role=role)

    def setvalue(self, text: str, aid=None, name=None, match=None,
                 hwnd=None, x=None, y=None, role=None) -> dict:
        return self.cmd("setvalue", aid=aid, name=name, match=match,
                        hwnd=hwnd, text=text, x=x, y=y, role=role)

    def toggle(self, aid=None, name=None, match=None, hwnd=None,
               x=None, y=None, role=None) -> dict:
        return self.cmd("toggle", aid=aid, name=name, match=match,
                        hwnd=hwnd, x=x, y=y, role=role)

    def select(self, aid=None, name=None, match=None, hwnd=None,
               x=None, y=None, role=None) -> dict:
        """UIA SelectionItemPattern.Select — выбор элемента (ListItem и пр.)
        без активации/двойного клика."""
        return self.cmd("select", aid=aid, name=name, match=match,
                        hwnd=hwnd, x=x, y=y, role=role)

    def focus(self, aid=None, name=None, match=None, hwnd=None,
              x=None, y=None, role=None) -> dict:
        """UIA SetFocus на элементе — нужен перед печатью в Tk/некоторые
        контролы (клик != keyboard-focus, урок из visible-дemos).
        x/y — screen-точка для безымянных виджетов."""
        return self.cmd("focus", aid=aid, name=name, match=match,
                        hwnd=hwnd, x=x, y=y, role=role)

    def type(self, text: str, aid=None, name=None, match=None,
             hwnd=None, enter: bool = False, cps: float = 40,
             role=None, x=None, y=None) -> dict:
        """Posted WM_CHAR в нативное окно элемента/окна. SendInput на
        hidden desktop невозможен — это единственный 'клавиатурный'
        канал. Для Unicode и Edit-контролов Tk/Win32."""
        return self.cmd("type", aid=aid, name=name, match=match, hwnd=hwnd,
                        text=text, enter=enter, cps=cps, role=role,
                        x=x, y=y)

    def scroll(self, direction="down", amount=3, aid=None, name=None,
               match=None, hwnd=None, x=None, y=None, role=None) -> dict:
        return self.cmd("scroll", direction=direction, amount=amount,
                        aid=aid, name=name, match=match, hwnd=hwnd,
                        x=x, y=y, role=role)

    def expand(self, aid=None, name=None, match=None, hwnd=None,
               x=None, y=None, role=None) -> dict:
        return self.cmd("expand", aid=aid, name=name, match=match,
                        hwnd=hwnd, x=x, y=y, role=role)

    def collapse(self, aid=None, name=None, match=None, hwnd=None,
                 x=None, y=None, role=None) -> dict:
        return self.cmd("collapse", aid=aid, name=name, match=match,
                        hwnd=hwnd, x=x, y=y, role=role)

    def key(self, vk, mods=None, match=None, hwnd=None) -> dict:
        """Posted WM_KEYDOWN/UP в окно/элемент. Для shortcuts вроде Ctrl+N,
        где WM_CHAR недостаточно. Не SendInput — hidden desktop only."""
        return self.cmd("key", vk=vk, mods=mods or [], match=match, hwnd=hwnd)

    def shot(self, out: str | Path, match: str | None = None,
             hwnd: int | None = None) -> dict:
        return self.cmd("shot", match=match, hwnd=hwnd, out=str(out))

    def launch(self, exe: str, args: list | None = None) -> dict:
        return self.cmd("launch", exe=exe, args=args)

    def atpoint(self, x: float, y: float, match: str | None = None,
                hwnd: int | None = None) -> dict:
        """Deepest-элемент под screen-точкой + toggle/value состояния."""
        return self.cmd("atpoint", x=x, y=y, match=match, hwnd=hwnd)

    def children(self, match: str | None = None, hwnd: int | None = None) -> dict:
        return self.cmd("children", match=match, hwnd=hwnd)

    def draw(self, points: list, match: str | None = None,
             hwnd: int | None = None) -> dict:
        """Posted-mouse полилиния (WM_LBUTTON*) в client-координаты окна.
        Tier-B для приложений, принимающих posted mouse (проверять!)."""
        return self.cmd("draw", points=points, match=match, hwnd=hwnd)

    def click(self, x: float, y: float, match: str | None = None,
              hwnd: int | None = None) -> dict:
        """Posted-mouse click по SCREEN-координатам; worker сам делает
        ScreenToClient на hidden desktop. Для диалогов/кнопок, где UIA
        InvokePattern не срабатывает."""
        return self.cmd("click", x=x, y=y, match=match, hwnd=hwnd)

    def dblclick(self, x: float, y: float, match: str | None = None,
                 hwnd: int | None = None) -> dict:
        """Posted-mouse двойной клик по SCREEN-координатам (два быстрых
        нажатия в одном вызове воркера). Для открытия файла в Проводнике."""
        return self.cmd("dblclick", x=x, y=y, match=match, hwnd=hwnd)

    def close(self, match: str | None = None, hwnd: int | None = None) -> dict:
        return self.cmd("close", match=match, hwnd=hwnd)

    def focus_window(self, match: str | None = None,
                     hwnd: int | None = None) -> dict:
        return self.cmd("focus_window", match=match, hwnd=hwnd)

    def foreground(self) -> dict:
        return self.cmd("foreground")

    def cdp_targets(self) -> dict:
        return self.cmd("cdp_targets")

    def cdp_eval(self, expr: str, match: str | None = None) -> dict:
        return self.cmd("cdp_eval", expr=expr, match=match)

    def cdp_verify(self, expr: str, match: str | None = None) -> dict:
        return self.cmd("cdp_verify", expr=expr, match=match)

    def cdp_fill(self, sel: str, value: str, match: str | None = None) -> dict:
        return self.cmd("cdp_fill", sel=sel, value=value, match=match)

    def cdp_click(self, sel: str, match: str | None = None) -> dict:
        return self.cmd("cdp_click", sel=sel, match=match)

    def cdp_open(self, url: str) -> dict:
        """Открыть url в новой вкладке CDP-Chrome на hidden desktop."""
        return self.cmd("cdp_open", url=url)

    def cdp_activate(self, match: str | None = None) -> dict:
        return self.cmd("cdp_activate", match=match)

    def cdp_launch(self, url: str = "about:blank", port: int = 9333,
                   exe: str | None = None) -> dict:
        """Запустить CDP-Chrome на hidden desktop (свежий temp-профиль,
        порт проверяется — уже живой инстанс не дублируется)."""
        return self.cmd("cdp_launch", url=url, port=port, exe=exe)

    # ---------- bench (R2-4) ----------
    def bench(self, n: int = 20, match: str | None = None,
              aid: str | None = None, cdp: bool = False,
              cdp_expr: str = "1+1") -> dict:
        """p50/p95 latency смешанного read-цикла: ping+windows+find.

        Честно меряет только то, что передано: без match/aid find
        пропускается (UNKNOWN-строки не считаются). cdp=True добавляет
        Runtime.evaluate round-trip к page target (web-канал)."""
        rows = []
        cdp_rows = []
        for _ in range(n):
            t0 = time.perf_counter()
            self.ping(timeout=5)
            self.windows()
            if match or aid:
                self.find(aid=aid, match=match)
            rows.append((time.perf_counter() - t0) * 1000)
            if cdp:
                t1 = time.perf_counter()
                self.cdp_eval(cdp_expr)
                cdp_rows.append((time.perf_counter() - t1) * 1000)
        rows.sort()
        p50 = rows[len(rows) // 2]
        p95 = rows[min(len(rows) - 1, int(len(rows) * 0.95))]
        out = {"n": n, "p50_ms": round(p50, 1),
               "p95_ms": round(p95, 1),
               "min_ms": round(rows[0], 1),
               "max_ms": round(rows[-1], 1)}
        if cdp_rows:
            cdp_rows.sort()
            out["cdp"] = {"n": len(cdp_rows),
                          "p50_ms": round(cdp_rows[len(cdp_rows) // 2], 1),
                          "p95_ms": round(
                              cdp_rows[min(len(cdp_rows) - 1,
                                           int(len(cdp_rows) * 0.95))], 1)}
        return {"ok": True, "verdict": "PASS", "data": out}


def _print(r: dict, as_json: bool) -> int:
    if as_json:
        print(json.dumps(r, ensure_ascii=False))
    else:
        verdict = r.get("verdict", "?")
        ms = r.get("ms", r.get("rtt_ms", "-"))
        err = r.get("error")
        print(f"[{verdict}] ms={ms}" + (f" error={err}" if err else ""))
        d = r.get("data")
        if isinstance(d, dict):
            slim = {k: v for k, v in d.items()
                    if k in ("count", "elements", "window", "hwnd", "name",
                             "ct", "rect", "value", "pages", "uptime",
                             "p50_ms", "p95_ms", "pid", "path", "mean")}
            if slim:
                print(json.dumps(slim, ensure_ascii=False))
            if "windows" in d:
                for w in d["windows"][:15]:
                    print(f"  {w['hwnd']:>12} {w['name'][:60]}")
            if "items" in d:
                for it in d["items"][:20]:
                    print(f"  ct={it.get('ct')} '{(it.get('name') or '')[:50]}'"
                          f" aid={it.get('aid','')} rect={it.get('rect')}")
            if "pages" in d:
                for pg in d["pages"]:
                    print(f"  page: {pg.get('title','')[:50]} {pg.get('url','')[:70]}")
    return 0 if r.get("ok") else 2


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--state-dir", default=str(STATE_DIR))
    ap.add_argument("--agent", default=str(AGENT))
    ap.add_argument("--desktop", default=DESKTOP)
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status")
    sub.add_parser("spawn")
    sub.add_parser("stop")
    sub.add_parser("ping")
    p = sub.add_parser("windows"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("tree")
    p.add_argument("--match"); p.add_argument("--hwnd", type=int)
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("find")
    p.add_argument("--aid"); p.add_argument("--name")
    p.add_argument("--match"); p.add_argument("--hwnd", type=int)
    p.add_argument("--json", action="store_true")
    for op in ("invoke", "setvalue", "toggle", "focus", "type"):
        p = sub.add_parser(op)
        p.add_argument("--aid"); p.add_argument("--name")
        p.add_argument("--match"); p.add_argument("--hwnd", type=int)
        p.add_argument("--x", type=float); p.add_argument("--y", type=float)
        p.add_argument("--text")
        p.add_argument("--enter", action="store_true")
        p.add_argument("--cps", type=float, default=40)
        p.add_argument("--json", action="store_true")
    p = sub.add_parser("shot")
    p.add_argument("--out", required=True)
    p.add_argument("--match"); p.add_argument("--hwnd", type=int)
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("atpoint")
    p.add_argument("x", type=float); p.add_argument("y", type=float)
    p.add_argument("--match"); p.add_argument("--hwnd", type=int)
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("children")
    p.add_argument("--match"); p.add_argument("--hwnd", type=int)
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("draw")
    p.add_argument("points", help="JSON [[x,y],...]")
    p.add_argument("--match"); p.add_argument("--hwnd", type=int)
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("click")
    p.add_argument("x", type=float); p.add_argument("y", type=float)
    p.add_argument("--match"); p.add_argument("--hwnd", type=int)
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("close")
    p.add_argument("--match"); p.add_argument("--hwnd", type=int)
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("focus-window")
    p.add_argument("--match"); p.add_argument("--hwnd", type=int)
    p.add_argument("--json", action="store_true")
    sub.add_parser("foreground").add_argument("--json", action="store_true")
    p = sub.add_parser("launch")
    p.add_argument("exe"); p.add_argument("args", nargs="*")
    p.add_argument("--json", action="store_true")
    sub.add_parser("cdp-targets")
    p = sub.add_parser("cdp-eval"); p.add_argument("expr")
    p.add_argument("--match"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("cdp-fill")
    p.add_argument("sel"); p.add_argument("value")
    p.add_argument("--match"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("cdp-click")
    p.add_argument("sel"); p.add_argument("--match")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("cdp-launch")
    p.add_argument("--url", default="about:blank")
    p.add_argument("--port", type=int, default=9333)
    p.add_argument("--exe")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("bench")
    p.add_argument("--n", type=int, default=20)
    p.add_argument("--match"); p.add_argument("--aid")
    p.add_argument("--cdp", action="store_true",
                   help="добавить cdp_eval round-trip в цикл")
    p.add_argument("--cdp-expr", default="1+1")
    p.add_argument("--json", action="store_true")

    a = ap.parse_args(argv)
    sd = Path(a.state_dir)

    if a.cmd == "status":
        d = desktop_open(a.desktop)
        print(json.dumps({"desktop": a.desktop, "handle": d,
                          "state_dir": str(sd), "agent": str(Path(a.agent)),
                          "agent_exists": Path(a.agent).exists()},
                         ensure_ascii=False, indent=1))
        return 0 if d else 2
    if a.cmd == "spawn":
        return _print(spawn_worker(sd, Path(a.agent)), True)
    if a.cmd == "stop":
        p = _paths(sd); p["done"].touch(exist_ok=True)
        print(json.dumps({"ok": True, "verdict": "EXECUTED"}))
        return 0

    hd = HiddenDesktop(state_dir=sd, agent=Path(a.agent),
                       desktop=a.desktop, auto_spawn=True)
    js = getattr(a, "json", False)
    c = a.cmd
    if c == "ping":
        return _print(hd.ping(), js)
    if c == "windows":
        return _print(hd.windows(), js)
    if c == "tree":
        return _print(hd.tree(match=a.match, hwnd=a.hwnd), js)
    if c == "find":
        return _print(hd.find(aid=a.aid, name=a.name, match=a.match,
                              hwnd=a.hwnd), js)
    if c == "setvalue":
        return _print(hd.setvalue(a.text or "", aid=a.aid, name=a.name,
                                  match=a.match, hwnd=a.hwnd,
                                  x=a.x, y=a.y), js)
    if c in ("invoke", "toggle", "focus"):
        return _print(getattr(hd, c)(aid=a.aid, name=a.name, match=a.match,
                                     hwnd=a.hwnd, x=a.x, y=a.y), js)
    if c == "type":
        return _print(hd.type(a.text or "", aid=a.aid, name=a.name,
                              match=a.match, hwnd=a.hwnd,
                              enter=a.enter, cps=a.cps), js)
    if c == "shot":
        return _print(hd.shot(a.out, match=a.match, hwnd=a.hwnd), js)
    if c == "atpoint":
        return _print(hd.atpoint(a.x, a.y, match=a.match, hwnd=a.hwnd), js)
    if c == "children":
        return _print(hd.children(match=a.match, hwnd=a.hwnd), js)
    if c == "draw":
        pts = json.loads(a.points)
        return _print(hd.draw(pts, match=a.match, hwnd=a.hwnd), js)
    if c == "click":
        return _print(hd.click(a.x, a.y, match=a.match, hwnd=a.hwnd), js)
    if c == "close":
        return _print(hd.close(match=a.match, hwnd=a.hwnd), js)
    if c == "focus-window":
        return _print(hd.focus_window(match=a.match, hwnd=a.hwnd), js)
    if c == "foreground":
        return _print(hd.foreground(), js)
    if c == "launch":
        return _print(hd.launch(a.exe, a.args), js)
    if c == "cdp-targets":
        return _print(hd.cdp_targets(), js)
    if c == "cdp-eval":
        return _print(hd.cdp_eval(a.expr, match=a.match), js)
    if c == "cdp-fill":
        return _print(hd.cdp_fill(a.sel, a.value, match=a.match), js)
    if c == "cdp-click":
        return _print(hd.cdp_click(a.sel, match=a.match), js)
    if c == "cdp-launch":
        return _print(hd.cdp_launch(url=a.url, port=a.port, exe=a.exe), js)
    if c == "bench":
        return _print(hd.bench(n=a.n, match=a.match, aid=a.aid,
                               cdp=a.cdp, cdp_expr=a.cdp_expr), js)
    return 2


if __name__ == "__main__":
    sys.exit(main())
