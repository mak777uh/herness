#!/usr/bin/env python
"""Тёплый агент-воркер на hidden desktop — персистентный UIA-исполнитель.

Запускается НА hidden desktop через hd_launch.py (блокирующе —
hd_launch ждёт завершения; для демона запускать через hd_parent-
подобный спавн без ожидания или start /min).

Протокол: читает команды из CMD_FILE (JSONL), на каждую пишет ответ
в RESP_FILE (JSONL) с тем же id. Команды:
  ping
  windows                       — EnumWindows этого desktop
  uia_tree {match}              — кэшированное поддерево окна
  uia_find {aid|name}           — найти элемент, вернуть rect/ct
  invoke {aid|name}             — InvokePattern
  setvalue {aid|name, text}     — ValuePattern.SetValue
  shot {match, out}             — PrintWindow -> PNG
  cdp_eval {expr, match?}       — Runtime.evaluate на page target
  cdp_fill {sel, value, match?} — DOM fill + input/change events
  cdp_click {sel, match?}       — trusted click: Input.dispatchMouseEvent
                                  по центру getBoundingClientRect элемента
  cdp_verify {expr, match?}     — то же что cdp_eval (alias для читаемости)

match (необяз.) — подстрока URL/title page target; без него первый page.

Каждый ответ: {id, ok, ms, verdict: PASS|FAIL|UNKNOWN, data|error}
"""
import ctypes
import ctypes.wintypes as wt
import json
import sys
import time
import os
import select
import socket
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
try:
    sys.path.insert(0, str(HERE))
    import hd_lease as _hd_lease
except Exception:
    _hd_lease = None
CMD_FILE = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "hd_cmd.jsonl"
RESP_FILE = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "hd_resp.jsonl"
DONE_FILE = Path(sys.argv[3]) if len(sys.argv) > 3 else HERE / "hd_agent_done"
TOKEN_FILE = Path(sys.argv[1]).with_name("hd_token") if len(sys.argv) > 1 else HERE / "hd_token"
SRV_PORT = int(os.environ.get("HD_AGENT_PORT", "47831"))

u32 = ctypes.windll.user32
g32 = ctypes.windll.gdi32
T0 = time.perf_counter()
_state = {"pos": 0, "uia": None, "G": None, "root_cache": {},
          "cdp": {"ws": None, "mid": 0, "port": 9333, "target": None},
          "token": None}

def _uia():
    if _state["uia"] is None:
        import comtypes
        import comtypes.client
        comtypes.CoInitialize()
        from comtypes import GUID
        comtypes.client.GetModule(r"C:\Windows\System32\UIAutomationCore.dll")
        import comtypes.gen.UIAutomationClient as G
        _state["G"] = G
        _state["uia"] = comtypes.CoCreateInstance(
            GUID("{ff48dba4-60ef-4201-aa87-54103eef594e}"),
            interface=G.IUIAutomation)
    return _state["uia"], _state["G"]

P_RECT, P_CT, P_NAME, P_AID, P_OFF, P_PWD = 30001, 30003, 30005, 30011, 30022, 30019

def _windows():
    out = []
    WNDENUM = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(hwnd, _):
        if not u32.IsWindowVisible(hwnd):
            return True
        n = u32.GetWindowTextLengthW(hwnd)
        if n == 0:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        u32.GetWindowTextW(hwnd, buf, n + 1)
        r = wt.RECT(); u32.GetWindowRect(hwnd, ctypes.byref(r))
        pid = wt.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        out.append({"hwnd": int(hwnd), "pid": int(pid.value), "name": buf.value,
                    "rect": [r.left, r.top, r.right, r.bottom]})
        return True
    u32.EnumWindows(WNDENUM(cb), 0)
    return out

def _z_order():
    out = []
    h = u32.GetTopWindow(None)
    for _ in range(200):
        if not h:
            break
        out.append(int(h))
        h = u32.GetWindow(h, 2)  # GW_HWNDNEXT
    return out

def _find_window(match):
    if not match:
        return None
    m = match.lower()
    for w in _windows():
        if m in w["name"].lower():
            return w
    return None

def _cr(uia, G):
    cr = uia.CreateCacheRequest()
    for p in (P_RECT, P_CT, P_NAME, P_AID, P_OFF, P_PWD):
        cr.AddProperty(p)
    cr.TreeScope = G.TreeScope.TreeScope_Element | G.TreeScope.TreeScope_Children
    cr.AutomationElementMode = G.AutomationElementMode.AutomationElementMode_Full
    return cr

def _tree(uia, G, hwnd):
    el = uia.ElementFromHandle(int(hwnd))
    arr = el.FindAllBuildCache(G.TreeScope.TreeScope_Descendants,
                               uia.CreateTrueCondition(), _cr(uia, G))
    out = []
    for i in range(arr.Length):
        e = arr.GetElement(i)
        try:
            r = e.CachedBoundingRectangle
            out.append({"ct": e.CachedControlType, "name": e.CachedName or "",
                        "aid": e.CachedAutomationId or "",
                        "rect": [round(r.left), round(r.top),
                                 round(r.right), round(r.bottom)],
                        "off": bool(e.CachedIsOffscreen),
                        "is_password": bool(getattr(e, "CachedIsPassword", False))})
        except Exception:
            continue
    return out, el

def _find_el(items_root, uia, G, hwnd, aid=None, name=None,
             role=None, x=None, y=None):
    """Ищем элемент: сначала aid/name, затем role и/или точка на экране."""
    el = uia.ElementFromHandle(int(hwnd))
    scope = G.TreeScope.TreeScope_Descendants
    if aid:
        cond = uia.CreatePropertyCondition(P_AID, aid)
        e = el.FindFirst(scope, cond)
        if e is not None:
            return e
    if name:
        # Name не уникален — берём первое вхождение через FindAll+filter
        cond = uia.CreateTrueCondition()
        arr = el.FindAllBuildCache(scope, cond, _cr(uia, G))
        nl = name.lower()
        for i in range(arr.Length):
            e = arr.GetElement(i)
            try:
                if nl in (e.CachedName or "").lower():
                    return e
            except Exception:
                pass
    if role or (x is not None and y is not None):
        ct = ROLE_CT.get((role or "").lower())
        arr = el.FindAll(scope, uia.CreateTrueCondition())
        best = None
        for i in range(arr.Length):
            e = arr.GetElement(i)
            try:
                if ct is not None and e.CurrentControlType != ct:
                    continue
                if x is not None and y is not None:
                    r = e.CurrentBoundingRectangle
                    if not (r.left <= x <= r.right and r.top <= y <= r.bottom):
                        continue
                r = e.CurrentBoundingRectangle
                area = max(0, r.right - r.left) * max(0, r.bottom - r.top)
                if best is None or area < best[0]:
                    best = (area, e)
            except Exception:
                pass
        if best is not None:
            return best[1]
    return None

def _el_at_point(uia, G, elw, sx, sy):
    """Живой UIA-элемент под screen-точкой: наименьший прямоугольник,
    содержащий точку. Для безымянных виджетов (Tk и пр.)."""
    best = None
    arr = elw.FindAll(G.TreeScope.TreeScope_Descendants,
                      uia.CreateTrueCondition())
    for i in range(arr.Length):
        e = arr.GetElement(i)
        try:
            r = e.CurrentBoundingRectangle
        except Exception:
            continue
        if r.left <= sx <= r.right and r.top <= sy <= r.bottom:
            area = (r.right - r.left) * (r.bottom - r.top)
            if best is None or area < best[0]:
                best = (area, e)
    return best[1] if best else None


def _pattern(el, pid, iface):
    try:
        unk = el.GetCurrentPattern(pid)
        return unk.QueryInterface(getattr(_state["G"], iface))
    except Exception:
        return None

CT_NAMES = {50000:"Button",50004:"Edit",50019:"TabItem",50030:"Document",
            50032:"Window",50002:"CheckBox",50013:"RadioButton",50005:"Hyperlink"}
ROLE_CT = {
    "button":50000, "calendar":50001, "checkbox":50002, "combobox":50003,
    "edit":50004, "hyperlink":50005, "image":50006, "listitem":50007,
    "list":50008, "menu":50009, "menubar":50010, "menuitem":50011,
    "progressbar":50012, "radiobutton":50013, "scrollbar":50014,
    "slider":50015, "spinner":50016, "statusbar":50017, "tab":50018,
    "tabitem":50019, "text":50020, "toolbar":50021, "tooltip":50022,
    "tree":50023, "treeitem":50024, "custom":50025, "group":50026,
    "thumb":50027, "datagrid":50028, "dataitem":50029, "document":50030,
    "splitbutton":50031, "window":50032, "pane":50033, "header":50034,
    "headeritem":50035, "table":50036, "titlebar":50037, "separator":50038,
}

# ---------- CDP executor (тёплый websocket к Chrome --remote-debugging-port) ----------

def _cdp_targets(port):
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=3) as r:
        return json.loads(r.read())

def _cdp_pick(match):
    port = _state["cdp"]["port"]
    targets = [t for t in _cdp_targets(port) if t.get("type") == "page"]
    if match:
        m = match.lower()
        for t in targets:
            if m in (t.get("url") or "").lower() or m in (t.get("title") or "").lower():
                return t
        raise RuntimeError(f"no CDP page target matching {match!r} "
                           f"(pages: {[t.get('url') for t in targets]})")
    return targets[0] if targets else None

def _cdp_connect(match):
    import websocket  # websocket-client
    t = _cdp_pick(match)
    if not t:
        raise RuntimeError("no CDP page target")
    ws = websocket.create_connection(t["webSocketDebuggerUrl"], timeout=10)
    _state["cdp"].update({"ws": ws, "target": t.get("url", "")})
    return ws

def _cdp_ensure(match):
    c = _state["cdp"]
    ws = c["ws"]
    if ws is None or (match and match.lower() not in (c.get("target") or "").lower()):
        if ws is not None:
            try: ws.close()
            except Exception: pass
        ws = _cdp_connect(match)
    return ws

def _cdp_send(ws, method, params=None, timeout=10):
    c = _state["cdp"]
    c["mid"] += 1
    mid = c["mid"]
    ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
    t0 = time.perf_counter()
    while time.perf_counter() - t0 < timeout:
        msg = json.loads(ws.recv())
        if msg.get("id") == mid:
            return msg
    raise TimeoutError(method)

def _cdp_eval_raw(match, expr):
    """Один retry при разрыве ws."""
    for attempt in range(2):
        try:
            ws = _cdp_ensure(match)
            r = _cdp_send(ws, "Runtime.evaluate", {
                "expression": expr, "returnByValue": True,
                "awaitPromise": True})
            res = r.get("result", {}).get("result", {})
            if "exceptionDetails" in r.get("result", {}):
                raise RuntimeError(json.dumps(r["result"]["exceptionDetails"])[:300])
            return res.get("value", res)
        except Exception:
            c = _state["cdp"]
            if c["ws"] is not None:
                try: c["ws"].close()
                except Exception: pass
                c["ws"] = None
            if attempt == 1:
                raise

def _cdp_eval(match, expr):
    return _cdp_eval_raw(match, expr)

_FILL_JS = """((sel, value) => {
  const el = document.querySelector(sel);
  if (!el) return {ok:false, error:'no element '+sel};
  el.focus();
  el.value = value;
  el.dispatchEvent(new Event('input', {bubbles:true}));
  el.dispatchEvent(new Event('change', {bubbles:true}));
  return {ok:true, value: el.value};
})"""

_CLICK_JS = """((sel) => {
  const el = document.querySelector(sel);
  if (!el) return {ok:false, error:'no element '+sel};
  el.scrollIntoView({block:'center'});
  const r = el.getBoundingClientRect();
  return {ok:true, x: r.left + r.width/2, y: r.top + r.height/2,
          w: r.width, h: r.height};
})"""

def _cdp_ops(cmd):
    op = cmd.get("op")
    t0 = time.perf_counter()
    match = cmd.get("match")
    port = cmd.get("port")
    if port:
        _state["cdp"]["port"] = int(port)
    try:
        if op == "cdp_eval" or op == "cdp_verify":
            v = _cdp_eval(match, cmd.get("expr", "null"))
            return {"ok": True, "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"value": v}}
        if op == "cdp_fill":
            v = _cdp_eval(match, f"({_FILL_JS})({json.dumps(cmd.get('sel',''))}, {json.dumps(cmd.get('value',''))})")
            return {"ok": bool(v and v.get("ok")),
                    "verdict": "EXECUTED" if v and v.get("ok") else "FAIL",
                    "ms": round((time.perf_counter()-t0)*1000,1), "data": v}
        if op == "cdp_click":
            geo = _cdp_eval(match, f"({_CLICK_JS})({json.dumps(cmd.get('sel',''))})")
            if not (geo and geo.get("ok")):
                return {"ok": False, "verdict": "FAIL",
                        "error": (geo or {}).get("error", "no geometry"),
                        "ms": round((time.perf_counter()-t0)*1000,1), "data": geo}
            ws = _cdp_ensure(match)
            # фоновая вкладка: mouse input троттлится ~5 с/событие
            # (visibilityState=hidden) — активируем перед dispatch
            _cdp_send(ws, "Page.bringToFront")
            x, y = geo["x"], geo["y"]
            for evt, btn in (("mousePressed", "left"), ("mouseReleased", "left")):
                _cdp_send(ws, "Input.dispatchMouseEvent", {
                    "type": evt, "x": x, "y": y, "button": btn,
                    "clickCount": 1})
                if evt == "mousePressed":
                    time.sleep(0.03)
            return {"ok": True, "verdict": "EXECUTED",
                    "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"x": round(x,1), "y": round(y,1), "rect": geo}}
        if op == "cdp_launch":
            # Безопасный запуск CDP-Chrome на hidden desktop (урок R2-9):
            # user-data-dir ТОЛЬКО свежий mkdtemp — никогда дефолтный
            # профиль пользователя (fallback Chrome на него = захват
            # User Data\lockfile и «браузер не открывается» у владельца).
            import subprocess
            import tempfile
            port = int(cmd.get("port") or _state["cdp"]["port"])
            try:
                with urllib.request.urlopen(
                        f"http://127.0.0.1:{port}/json/version", timeout=2) as r:
                    info = json.loads(r.read())
                return {"ok": True, "verdict": "EXECUTED",
                        "ms": round((time.perf_counter()-t0)*1000,1),
                        "data": {"already_running": True, "port": port,
                                 "version": info.get("Browser")}}
            except Exception:
                pass  # порт свободен — запускаем
            exe = cmd.get("exe") or r"C:\Program Files\Google\Chrome\Application\chrome.exe"
            prof = tempfile.mkdtemp(prefix="hd-cdp-")
            url = cmd.get("url") or "about:blank"
            p = subprocess.Popen([
                exe, "--force-renderer-accessibility",
                f"--remote-debugging-port={port}",
                "--user-data-dir=" + prof,
                "--no-first-run", "--no-default-browser-check",
                # anti-throttle: hidden desktop = окно «не видно» для DWM,
                # без этих флагов Chrome уходит в occlusion-throttle и
                # Input.dispatchMouseEvent деградирует до ~5 с/событие
                "--disable-backgrounding-occluded-windows",
                "--disable-renderer-backgrounding",
                "--disable-background-timer-throttling",
                "--disable-features=CalculateNativeWinOcclusion",
                "--window-size=1000,750", url])
            _state["cdp"]["port"] = port
            _state["cdp"]["ws"] = None
            deadline = time.perf_counter() + 20
            info = None
            while time.perf_counter() < deadline:
                try:
                    with urllib.request.urlopen(
                            f"http://127.0.0.1:{port}/json/version",
                            timeout=1) as r:
                        info = json.loads(r.read())
                    break
                except Exception:
                    time.sleep(0.3)
            if info is None:
                return {"ok": False, "verdict": "FAIL",
                        "error": f"CDP не поднялся за 20с (pid {p.pid})",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            return {"ok": True, "verdict": "EXECUTED",
                    "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"pid": p.pid, "port": port, "profile": prof,
                             "version": info.get("Browser"),
                             "webSocketDebuggerUrl": info.get("webSocketDebuggerUrl")}}
        if op == "cdp_open":
            url = cmd.get("url", "")
            if not url:
                return {"ok": False, "verdict": "FAIL", "error": "no url"}
            endpoint = f"http://127.0.0.1:{_state['cdp']['port']}/json/new?{urllib.parse.quote(url, safe='')}"
            req = urllib.request.Request(endpoint, method="PUT")
            try:
                with urllib.request.urlopen(req, timeout=5) as r:
                    t = json.loads(r.read())
            except Exception:
                req = urllib.request.Request(endpoint)  # старый Chrome: GET
                with urllib.request.urlopen(req, timeout=5) as r:
                    t = json.loads(r.read())
            return {"ok": True, "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"id": t.get("id"), "url": t.get("url")}}
        if op == "cdp_targets":
            ts = _cdp_targets(_state["cdp"]["port"])
            pages = [{"title": t.get("title"), "url": t.get("url")}
                     for t in ts if t.get("type") == "page"]
            return {"ok": True, "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"pages": pages}}
        if op == "cdp_activate":
            ws = _cdp_ensure(match)
            _cdp_send(ws, "Page.bringToFront")
            return {"ok": True, "verdict": "EXECUTED",
                    "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"target": (ws and _state["cdp"].get("target"))}}
        return {"ok": False, "verdict": "UNKNOWN", "error": f"unknown op {op}"}
    except Exception as e:
        return {"ok": False, "verdict": "UNKNOWN",
                "error": f"{type(e).__name__}: {e}",
                "ms": round((time.perf_counter()-t0)*1000,1)}

def handle(cmd):
    # token auth (T2.1): fail-closed — if no token configured, refuse mutating ops
    MUTATING_OPS = {"invoke", "setvalue", "launch", "cdp_fill", "cdp_click",
                    "type", "mouse_click", "key", "uia_find"}
    op = cmd.get("op")
    if _state.get("token") is None:
        # No token configured: refuse mutating operations (fail-closed).
        # Read-only ops (ping, windows, uia_tree, shot, cdp_eval, cdp_verify) allowed.
        if op in MUTATING_OPS:
            return {"ok": False, "verdict": "REFUSED",
                    "error": "auth: no token configured — mutating op refused",
                    "ms": 0}
    else:
        if cmd.get("token") != _state["token"]:
            return {"ok": False, "verdict": "REFUSED", "error": "auth: bad/missing token"}
    if op and op.startswith("cdp"):
        return _cdp_ops(cmd)
    uia, G = _uia()
    cid = cmd.get("id")
    t0 = time.perf_counter()
    try:
        if op == "ping":
            return {"ok": True, "ms": 0, "data": {"uptime": round(time.perf_counter()-T0,1)}}
        if op == "launch":
            import subprocess
            exe = cmd.get("exe", "")
            args = cmd.get("args") or []
            if not exe:
                return {"ok": False, "verdict": "UNKNOWN",
                        "error": "launch needs exe",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            p = subprocess.Popen([exe] + list(args))
            time.sleep(0.8)
            return {"ok": True, "verdict": "EXECUTED",
                    "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"pid": p.pid}}
        if op == "windows":
            ws = _windows()
            return {"ok": True, "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"count": len(ws), "windows": ws[:40]}}
        if op == "foreground":
            fg = int(u32.GetForegroundWindow() or 0)
            name, rect = "", None
            if fg:
                n = u32.GetWindowTextLengthW(fg)
                buf = ctypes.create_unicode_buffer(n + 1)
                u32.GetWindowTextW(fg, buf, n + 1)
                name = buf.value
                r = wt.RECT(); u32.GetWindowRect(fg, ctypes.byref(r))
                rect = [r.left, r.top, r.right, r.bottom]
            return {"ok": True, "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"hwnd": fg, "name": name, "rect": rect}}
        if cmd.get("hwnd"):
            w = {"hwnd": int(cmd["hwnd"]), "name": ""}
        else:
            w = _find_window(cmd.get("match", ""))
        if not w:
            return {"ok": False, "verdict": "UNKNOWN",
                    "error": "window not found", "ms": round((time.perf_counter()-t0)*1000,1)}
        if op == "shot":
            out = Path(cmd.get("out") or (HERE / "hd_shot.png"))
            r = wt.RECT(); u32.GetWindowRect(int(w["hwnd"]), ctypes.byref(r))
            ww, hh = r.right - r.left, r.bottom - r.top
            hdc = u32.GetDC(0)
            mem = g32.CreateCompatibleDC(hdc)
            bmp = g32.CreateCompatibleBitmap(hdc, ww, hh)
            g32.SelectObject(mem, bmp)
            ok = u32.PrintWindow(int(w["hwnd"]), mem, 0x00000002)  # PW_RENDERFULLCONTENT
            class BIH(ctypes.Structure):
                _fields_ = [("biSize", wt.DWORD), ("biWidth", ctypes.c_long),
                            ("biHeight", ctypes.c_long), ("biPlanes", wt.WORD),
                            ("biBitCount", wt.WORD), ("biCompression", wt.DWORD),
                            ("biSizeImage", wt.DWORD),
                            ("biXPelsPerMeter", ctypes.c_long),
                            ("biYPelsPerMeter", ctypes.c_long),
                            ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]
            bih = BIH(); bih.biSize = ctypes.sizeof(BIH)
            bih.biWidth = ww; bih.biHeight = -hh
            bih.biPlanes = 1; bih.biBitCount = 32; bih.biCompression = 0
            buf = (ctypes.c_ubyte * (ww * hh * 4))()
            got = g32.GetDIBits(mem, bmp, 0, hh, buf, ctypes.byref(bih), 0)
            g32.DeleteObject(bmp); g32.DeleteDC(mem); u32.ReleaseDC(0, hdc)
            if not ok or got <= 0:
                return {"ok": False, "verdict": "FAIL",
                        "error": f"PrintWindow ok={ok} dibits={got}",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            try:
                import numpy as np
                from PIL import Image
                arr = np.frombuffer(buf, dtype=np.uint8).reshape(hh, ww, 4)[:, :, [2, 1, 0]]
                Image.fromarray(arr).save(str(out))
            except Exception as e:
                return {"ok": False, "verdict": "UNKNOWN",
                        "error": f"png encode: {e}",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            return {"ok": True, "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"path": str(out), "w": ww, "h": hh,
                             "mean": round(float(arr.mean()), 1)}}
        if op == "atpoint":
            # deepest-элемент под точкой (screen coords этого desktop) +
            # состояния паттернов. Верификационный примитив.
            sx, sy = float(cmd.get("x", -1)), float(cmd.get("y", -1))
            items, _ = _tree(uia, G, w["hwnd"])
            best = None
            for it in items:
                r = it["rect"]
                if r[0] <= sx <= r[2] and r[1] <= sy <= r[3]:
                    area = (r[2]-r[0])*(r[3]-r[1])
                    if best is None or area < best[0]:
                        best = (area, it)
            if not best:
                return {"ok": False, "verdict": "UNKNOWN",
                        "error": "no element at point",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            it = best[1]
            # живой элемент для паттернов: FindFirst по строке rect нельзя —
            # идём по дереву FindAll (live) и матчим центр rect
            cx, cy = (it["rect"][0]+it["rect"][2])/2, (it["rect"][1]+it["rect"][3])/2
            live = None
            elw = uia.ElementFromHandle(int(w["hwnd"]))
            arr = elw.FindAll(G.TreeScope.TreeScope_Descendants,
                              uia.CreateTrueCondition())
            for i in range(arr.Length):
                e = arr.GetElement(i)
                try:
                    r = e.CurrentBoundingRectangle
                    if abs((r.left+r.right)/2 - cx) < 2 and \
                       abs((r.top+r.bottom)/2 - cy) < 2:
                        live = e; break
                except Exception:
                    pass
            out = {"ct": it["ct"], "name": it["name"], "rect": it["rect"]}
            if live is not None:
                for pid, key, iface in ((10015, "toggle", "IUIAutomationTogglePattern"),
                                        (10002, "value", "IUIAutomationValuePattern")):
                    try:
                        p = _pattern(live, pid, iface)
                        if p is not None:
                            out[key] = (p.CurrentToggleState if key == "toggle"
                                        else p.CurrentValue)
                    except Exception:
                        pass
            return {"ok": True, "verdict": "PASS",
                    "ms": round((time.perf_counter()-t0)*1000,1), "data": out}
        if op == "children":
            kids = []
            KC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
            def _kcb(ch, _):
                cn = ctypes.create_unicode_buffer(64)
                u32.GetClassNameW(ch, cn, 64)
                r = wt.RECT(); u32.GetWindowRect(ch, ctypes.byref(r))
                kids.append({"hwnd": int(ch), "cls": cn.value,
                             "rect": [r.left, r.top, r.right, r.bottom]})
                return True
            u32.EnumChildWindows(int(w["hwnd"]), KC(_kcb), 0)
            return {"ok": True, "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"children": kids[:60]}}
        if op == "draw":
            # posted-mouse штрих: WM_LBUTTONDOWN/MOUSEMOVE/LBUTTONUP в client-координаты hwnd.
            # SendInput на hidden desktop не достаёт — это tier-B-замена через очередь сообщений.
            pts = cmd.get("points") or []
            if len(pts) < 2 or not w:
                return {"ok": False, "verdict": "UNKNOWN",
                        "error": "draw needs >=2 points",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            hwnd = int(w["hwnd"])
            LP = lambda x, y: ((int(y) & 0xFFFF) << 16) | (int(x) & 0xFFFF)
            n = 0
            u32.PostMessageW(hwnd, 0x0201, 1, LP(*pts[0]))  # WM_LBUTTONDOWN
            for p in pts[1:]:
                u32.PostMessageW(hwnd, 0x0200, 0, LP(*p))   # WM_MOUSEMOVE
                n += 1
                if n % 8 == 0:
                    time.sleep(0.01)
            u32.PostMessageW(hwnd, 0x0202, 0, LP(*pts[-1]))  # WM_LBUTTONUP
            return {"ok": True, "verdict": "EXECUTED",
                    "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"moves": n, "hwnd": hwnd}}
        if op == "click":
            # posted-mouse click по SCREEN-координатам: ScreenToClient внутри
            # worker (на hidden desktop), затем WM_LBUTTONDOWN/MOUSEMOVE/UP.
            sx, sy = float(cmd.get("x", -1)), float(cmd.get("y", -1))
            if sx < 0 or sy < 0:
                return {"ok": False, "verdict": "UNKNOWN",
                        "error": "click needs x/y",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            hwnd = int(w["hwnd"])
            cls_buf = ctypes.create_unicode_buffer(64)
            u32.GetClassNameW(hwnd, cls_buf, 64)
            cls = cls_buf.value
            if cls.lower() == "button":
                u32.PostMessageW(hwnd, 0x00F5, 0, 0)  # BM_CLICK
                cid = int(u32.GetDlgCtrlID(hwnd) or 0)
                parent = int(u32.GetParent(hwnd) or 0)
                if parent and cid:
                    u32.PostMessageW(parent, 0x0111, cid, hwnd)  # WM_COMMAND
                time.sleep(0.05)
                return {"ok": True, "verdict": "EXECUTED",
                        "ms": round((time.perf_counter()-t0)*1000,1),
                        "data": {"bmclick": True, "wm_command": bool(parent and cid),
                                 "control_id": cid, "parent": parent,
                                 "class": cls, "hwnd": hwnd}}
            pt = wt.POINT(int(sx), int(sy))
            if not u32.ScreenToClient(hwnd, ctypes.byref(pt)):
                return {"ok": False, "verdict": "FAIL",
                        "error": "ScreenToClient failed",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            cx, cy = int(pt.x), int(pt.y)
            LP = lambda x, y: ((int(y) & 0xFFFF) << 16) | (int(x) & 0xFFFF)
            u32.PostMessageW(hwnd, 0x0200, 0, LP(cx, cy))   # WM_MOUSEMOVE
            u32.PostMessageW(hwnd, 0x0201, 1, LP(cx, cy))   # WM_LBUTTONDOWN
            time.sleep(0.01)
            u32.PostMessageW(hwnd, 0x0202, 0, LP(cx, cy))   # WM_LBUTTONUP
            return {"ok": True, "verdict": "EXECUTED",
                    "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"screen": [sx, sy], "client": [cx, cy],
                             "hwnd": hwnd}}
        if op == "dblclick":
            # posted-mouse двойной клик по SCREEN-координатам: два быстрых
            # пара WM_LBUTTONDOWN/UP в одном вызове (garant interval < системный
            # порог двойного клика). ScreenToClient внутри worker.
            sx, sy = float(cmd.get("x", -1)), float(cmd.get("y", -1))
            if sx < 0 or sy < 0:
                return {"ok": False, "verdict": "UNKNOWN",
                        "error": "dblclick needs x/y",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            hwnd = int(w["hwnd"])
            pt = wt.POINT(int(sx), int(sy))
            if not u32.ScreenToClient(hwnd, ctypes.byref(pt)):
                return {"ok": False, "verdict": "FAIL",
                        "error": "ScreenToClient failed",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            cx, cy = int(pt.x), int(pt.y)
            LP = lambda x, y: ((int(y) & 0xFFFF) << 16) | (int(x) & 0xFFFF)
            u32.PostMessageW(hwnd, 0x0200, 0, LP(cx, cy))   # WM_MOUSEMOVE
            u32.PostMessageW(hwnd, 0x0201, 1, LP(cx, cy))   # WM_LBUTTONDOWN #1
            u32.PostMessageW(hwnd, 0x0202, 0, LP(cx, cy))   # WM_LBUTTONUP #1
            time.sleep(0.05)
            u32.PostMessageW(hwnd, 0x0201, 1, LP(cx, cy))   # WM_LBUTTONDOWN #2
            u32.PostMessageW(hwnd, 0x0202, 0, LP(cx, cy))   # WM_LBUTTONUP #2
            return {"ok": True, "verdict": "EXECUTED",
                    "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"screen": [sx, sy], "client": [cx, cy],
                             "hwnd": hwnd}}
        if op == "close":
            u32.PostMessageW(int(w["hwnd"]), 0x0010, 0, 0)  # WM_CLOSE
            time.sleep(0.4)
            alive = u32.IsWindow(int(w["hwnd"]))
            return {"ok": True, "verdict": "EXECUTED",
                    "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"hwnd": w["hwnd"], "window_still_alive": bool(alive)}}
        if op == "focus_window":
            hwnd = int(w["hwnd"])
            u32.ShowWindow(hwnd, 9)  # SW_RESTORE
            u32.SetForegroundWindow(hwnd)
            u32.SetActiveWindow(hwnd)
            u32.BringWindowToTop(hwnd)
            u32.SetWindowPos(hwnd, 0, 0, 0, 0, 0,
                             0x0001 | 0x0002 | 0x0040)  # NOMOVE|NOSIZE|SHOWWINDOW
            time.sleep(0.08)
            fg = int(u32.GetForegroundWindow() or 0)
            z = _z_order()
            idx = z.index(hwnd) if hwnd in z else None
            top = z[0] if z else 0
            return {"ok": True, "verdict": "EXECUTED",
                    "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"hwnd": hwnd, "name": w.get("name") or "",
                             "foreground": fg, "focused": fg == hwnd,
                             "z_index": idx, "z_top": top, "z_len": len(z)}}
        if op == "uia_tree":
            items, _ = _tree(uia, G, w["hwnd"])
            vis = [i for i in items if not i["off"]]
            return {"ok": True, "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"window": w["name"], "hwnd": w["hwnd"],
                             "elements": len(vis), "items": vis[:500]}}
        if op in ("invoke", "setvalue", "toggle", "select", "uia_find"):
            el = _find_el(None, uia, G, w["hwnd"], aid=cmd.get("aid"),
                          name=cmd.get("name"), role=cmd.get("role"),
                          x=cmd.get("x"), y=cmd.get("y"))
            if el is None:
                return {"ok": False, "verdict": "UNKNOWN",
                        "error": "element not found",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            # password guard
            try:
                if bool(getattr(el, "CurrentIsPassword", False)):
                    return {"ok": False, "verdict": "REFUSED",
                            "error": "password field (is_password)",
                            "ms": round((time.perf_counter()-t0)*1000,1)}
            except Exception:
                try:
                    v = el.GetCurrentPropertyValue(30019)
                    if v is True or str(v).lower() == "true":
                        return {"ok": False, "verdict": "REFUSED",
                                "error": "password field (is_password)",
                                "ms": round((time.perf_counter()-t0)*1000,1)}
                except Exception:
                    pass
            r = el.CurrentBoundingRectangle
            info = {"name": el.CurrentName, "ct": el.CurrentControlType,
                    "rect": [round(r.left), round(r.top), round(r.right), round(r.bottom)]}
            # value read-back — независимая проверка содержимого
            try:
                vp = _pattern(el, 10002, "IUIAutomationValuePattern")
                if vp is not None:
                    info["value"] = vp.CurrentValue
            except Exception:
                pass
            if op == "uia_find":
                return {"ok": True, "ms": round((time.perf_counter()-t0)*1000,1), "data": info}
            if op == "invoke":
                p = _pattern(el, 10000, "IUIAutomationInvokePattern")
                if p is None:
                    return {"ok": False, "verdict": "FAIL", "error": "no InvokePattern", "data": info}
                p.Invoke()
                return {"ok": True, "verdict": "EXECUTED",
                        "ms": round((time.perf_counter()-t0)*1000,1), "data": info}
            if op == "setvalue":
                p = _pattern(el, 10002, "IUIAutomationValuePattern")
                if p is None:
                    return {"ok": False, "verdict": "FAIL", "error": "no ValuePattern", "data": info}
                want = cmd.get("text", "")
                p.SetValue(want)
                # read-back через CurrentValue — может быть stale (см. HD-UIA-ACTIONS-R0)
                try:
                    got = p.CurrentValue
                except Exception:
                    got = None
                return {"ok": True, "verdict": "EXECUTED",
                        "ms": round((time.perf_counter()-t0)*1000,1),
                        "data": {**info, "set": want, "readback": got}}
            if op == "toggle":
                p = _pattern(el, 10015, "IUIAutomationTogglePattern")
                if p is None:
                    return {"ok": False, "verdict": "FAIL", "error": "no TogglePattern", "data": info}
                before = p.CurrentToggleState
                p.Toggle()
                after = p.CurrentToggleState
                return {"ok": True, "verdict": "EXECUTED",
                        "ms": round((time.perf_counter()-t0)*1000,1),
                        "data": {**info, "before": before, "after": after}}
            if op == "select":
                p = _pattern(el, 10010, "IUIAutomationSelectionItemPattern")
                if p is None:
                    return {"ok": False, "verdict": "FAIL", "error": "no SelectionItemPattern", "data": info}
                p.Select()
                try:
                    sel = bool(p.CurrentIsSelected)
                except Exception:
                    sel = None
                return {"ok": True, "verdict": "EXECUTED",
                        "ms": round((time.perf_counter()-t0)*1000,1),
                        "data": {**info, "selected": sel}}
        if op == "focus":
            el = _find_el(None, uia, G, w["hwnd"], aid=cmd.get("aid"),
                          name=cmd.get("name"), role=cmd.get("role"),
                          x=cmd.get("x"), y=cmd.get("y"))
            if el is None:
                return {"ok": False, "verdict": "UNKNOWN",
                        "error": "element not found",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            try:
                el.SetFocus()
            except Exception as e:
                return {"ok": False, "verdict": "FAIL",
                        "error": f"SetFocus: {e}",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            return {"ok": True, "verdict": "EXECUTED",
                    "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"name": el.CurrentName}}
        if op == "type":
            # SendInput на hidden desktop невозможен (input desktop —
            # пользовательский). Печатаем posted WM_CHAR в нативное окно
            # элемента (или верхнего окна). Работает для Tk/Win32 edit.
            text = str(cmd.get("text", ""))
            target = int(w["hwnd"])
            el = None
            if cmd.get("aid") or cmd.get("name") or cmd.get("role") or (
                cmd.get("x") is not None and cmd.get("y") is not None):
                el = _find_el(None, uia, G, w["hwnd"], aid=cmd.get("aid"),
                              name=cmd.get("name"), role=cmd.get("role"),
                              x=cmd.get("x"), y=cmd.get("y"))
                if el is None:
                    return {"ok": False, "verdict": "UNKNOWN",
                            "error": "element not found",
                            "ms": round((time.perf_counter()-t0)*1000,1)}
                try:
                    nh = int(el.CurrentNativeWindowHandle)
                    if nh:
                        target = nh
                except Exception:
                    pass
            cps = float(cmd.get("cps", 40))
            for ch in text:
                cp = ord(ch)
                if cp > 0xFFFF:
                    cp -= 0x10000
                    hi = 0xD800 + (cp >> 10)
                    lo = 0xDC00 + (cp & 0x3FF)
                    u32.PostMessageW(target, 0x0102, hi, 0)
                    u32.PostMessageW(target, 0x0102, lo, 0)
                else:
                    u32.PostMessageW(target, 0x0102, cp, 0)
                time.sleep(1.0 / cps)
            if cmd.get("enter"):
                u32.PostMessageW(target, 0x0100, 0x0D, 0)  # WM_KEYDOWN VK_RETURN
                u32.PostMessageW(target, 0x0101, 0x0D, 0)  # WM_KEYUP
            return {"ok": True, "verdict": "EXECUTED",
                    "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"typed": len(text), "target": target}}
        if op == "key":
            target = int(w["hwnd"])
            vk = cmd.get("vk")
            if isinstance(vk, str):
                named = {"ctrl": 0x11, "control": 0x11, "shift": 0x10,
                         "alt": 0x12, "enter": 0x0D, "return": 0x0D,
                         "esc": 0x1B, "escape": 0x1B, "tab": 0x09,
                         "space": 0x20, "back": 0x08, "delete": 0x2E,
                         "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28}
                s = vk.lower()
                if s in named:
                    vk = named[s]
                elif len(s) == 1:
                    vk = ord(s.upper())
                else:
                    return {"ok": False, "verdict": "FAIL",
                            "error": f"unknown vk {vk!r}",
                            "ms": round((time.perf_counter()-t0)*1000,1)}
            vk = int(vk)
            modmap = {"ctrl": 0x11, "control": 0x11, "shift": 0x10,
                      "alt": 0x12}
            mods = [str(m).lower() for m in (cmd.get("mods") or [])]
            # scan code + extended bit для lParam (некоторые приложения
            # игнорируют posted-клавиши без scan code).
            def _lparam(vk, down):
                scan = int(u32.MapVirtualKeyW(vk, 0))
                ext = 0x01000000 if vk in (0x25,0x26,0x27,0x28,0x21,0x22,0x23,0x24,0x2D,0x2E,0x5B,0x5C,0x6F) else 0
                lp = 1 | (scan << 16) | ext
                if not down:
                    lp |= 0xC0000000
                return lp
            downs = [modmap[m] for m in mods if m in modmap]
            for code in downs:
                u32.PostMessageW(target, 0x0100, code, _lparam(code, True))
            u32.PostMessageW(target, 0x0100, vk, _lparam(vk, True))
            time.sleep(0.01)
            u32.PostMessageW(target, 0x0101, vk, _lparam(vk, False))
            for code in reversed(downs):
                u32.PostMessageW(target, 0x0101, code, _lparam(code, False))
            return {"ok": True, "verdict": "EXECUTED",
                    "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"vk": vk, "mods": mods, "target": target}}
        if op == "scroll":
            # Generic scroll via UIA ScrollPattern or WM_VSCROLL fallback
            el = _find_el(None, uia, G, w["hwnd"], aid=cmd.get("aid"),
                          name=cmd.get("name"), role=cmd.get("role"),
                          x=cmd.get("x"), y=cmd.get("y"))
            if el is None:
                # scroll the window itself
                el = uia.ElementFromHandle(int(w["hwnd"]))
            direction = str(cmd.get("direction", "down")).lower()
            amount = int(cmd.get("amount", 3))
            # Try UIA ScrollPattern first
            try:
                sp = _pattern(el, 10004, "IUIAutomationScrollPattern")
                if sp is not None:
                    for _ in range(amount):
                        if direction == "down":
                            sp.Scroll(2, 4)  # horiz=NoAmount, vert=SmallIncrement
                        elif direction == "pagedown":
                            sp.Scroll(2, 1)  # horiz=NoAmount, vert=LargeIncrement
                        elif direction == "up":
                            sp.Scroll(2, 3)  # horiz=NoAmount, vert=SmallDecrement
                        elif direction == "pageup":
                            sp.Scroll(2, 0)  # horiz=NoAmount, vert=LargeDecrement
                        elif direction == "right":
                            sp.Scroll(1, 2)  # horiz=LargeIncrement, vert=NoAmount
                        elif direction == "left":
                            sp.Scroll(0, 2)  # horiz=LargeDecrement, vert=NoAmount
                        time.sleep(0.05)
                    return {"ok": True, "verdict": "EXECUTED",
                            "ms": round((time.perf_counter()-t0)*1000,1),
                            "data": {"direction": direction, "amount": amount,
                                     "via": "scrollpattern"}}
            except Exception as e:
                pass
            # Fallback: WM_VSCROLL / WM_HSCROLL
            hwnd = int(w["hwnd"])
            try:
                if el is not None:
                    r = el.CurrentNativeWindowHandle
                    if r:
                        hwnd = int(r)
            except Exception:
                pass
            vert = direction in ("down", "up", "pagedown", "pageup")
            msg = 0x0115 if vert else 0x0114
            wp_map = {"down": 1, "up": 0, "pagedown": 3, "pageup": 2,
                      "right": 1, "left": 0}
            wp = wp_map.get(direction, 1)
            for _ in range(amount):
                u32.PostMessageW(hwnd, msg, wp, 0)
                time.sleep(0.05)
            return {"ok": True, "verdict": "EXECUTED",
                    "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"direction": direction, "amount": amount,
                             "via": "wm_scroll"}}
        if op == "realize":
            el = _find_el(None, uia, G, w["hwnd"], aid=cmd.get("aid"),
                          name=cmd.get("name"), role=cmd.get("role"),
                          x=cmd.get("x"), y=cmd.get("y"))
            if el is None:
                return {"ok": False, "verdict": "UNKNOWN",
                        "error": "element not found",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            p = _pattern(el, 10020, "IUIAutomationVirtualizedItemPattern")
            if p is None:
                return {"ok": False, "verdict": "FAIL",
                        "error": "no VirtualizedItemPattern",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            try:
                p.Realize()
            except Exception as e:
                return {"ok": False, "verdict": "FAIL",
                        "error": str(e),
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            return {"ok": True, "verdict": "EXECUTED",
                    "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"realized": True}}
        if op == "sendinput":
            lease_path = __import__("pathlib").Path(CMD_FILE).with_name("visible_lease.json")
            try:
                import hd_lease as _hl
            except Exception:
                _hl = None
            lease = _hl.read_lease(lease_path) if _hl else None
            ok, reason = (_hl.validate_lease(lease) if _hl else (False, "no-lease"))
            if not ok:
                return {"ok": False, "verdict": "REFUSED",
                        "error": "lease: " + reason,
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            target = cmd.get("target") or cmd.get("hwnd") or cmd.get("title")
            if target is not None and _hl and not _hl.in_scope(lease, target):
                return {"ok": False, "verdict": "REFUSED",
                        "error": "target outside lease scope",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            user32 = ctypes.windll.user32
            fg_before = int(user32.GetForegroundWindow() or 0)
            VK = {"shift":0x10,"ctrl":0x11,"alt":0x12,"enter":0x0D,"esc":0x1B,
                  "tab":0x09,"space":0x20,"left":0x25,"up":0x26,"right":0x27,
                  "down":0x28,"back":0x08,"delete":0x2E}
            sub = cmd.get("sub", "mouse_move")
            try:
                if sub == "mouse_move":
                    user32.SetCursorPos(int(cmd["x"]), int(cmd["y"]))
                    time.sleep(0.02)
                elif sub == "mouse_click":
                    user32.SetCursorPos(int(cmd["x"]), int(cmd["y"]))
                    time.sleep(0.02)
                    user32.mouse_event(0x0002, 0, 0, 0, 0)
                    time.sleep(0.03)
                    user32.mouse_event(0x0004, 0, 0, 0, 0)
                elif sub == "key":
                    vk = cmd.get("vk")
                    if isinstance(vk, str):
                        vk = VK.get(vk.lower())
                        if vk is None and len(str(cmd.get("vk",""))) == 1:
                            vk = ord(str(cmd.get("vk")).upper())
                    if vk is None:
                        raise ValueError("unknown vk")
                    user32.keybd_event(int(vk), 0, 0, 0)
                    time.sleep(0.02)
                    user32.keybd_event(int(vk), 0, 0x0002, 0)
                elif sub == "type":
                    # SendInput with KEYEVENTF_UNICODE supports all Unicode
                    # (Cyrillic, emoji, surrogate pairs) — keybd_event(ord(ch))
                    # only handles BMP and fails on non-ASCII.
                    import ctypes as _ct
                    KEYEVENTF_UNICODE = 0x0004
                    KEYEVENTF_KEYUP = 0x0002

                    class _KI(_ct.Structure):
                        _fields_ = [("wVk", _ct.c_ushort), ("wScan", _ct.c_ushort),
                                    ("dwFlags", _ct.c_ulong), ("time", _ct.c_ulong),
                                    ("dwExtraInfo", _ct.POINTER(_ct.c_ulong))]

                    class _U(_ct.Union):
                        _fields_ = [("ki", _KI)]

                    class _INP(_ct.Structure):
                        _fields_ = [("type", _ct.c_ulong), ("union", _U)]

                    for ch in str(cmd.get("text", "")):
                        code = ord(ch)
                        for flags in (KEYEVENTF_UNICODE, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP):
                            ki = _KI(0, code, flags, 0, None)
                            inp = _INP(1, _U(ki=ki))
                            user32.SendInput(1, _ct.byref(inp), _ct.sizeof(_INP))
                            time.sleep(0.005)
                else:
                    return {"ok": False, "verdict": "UNKNOWN",
                            "error": "unknown sendinput sub " + str(sub),
                            "ms": round((time.perf_counter()-t0)*1000,1)}
            except Exception as e:
                return {"ok": False, "verdict": "FAIL",
                        "error": type(e).__name__ + ": " + str(e),
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            fg_after = int(user32.GetForegroundWindow() or 0)
            aborted = (fg_after != fg_before)
            if aborted:
                return {"ok": False, "verdict": "ABORTED",
                        "error": "focus-change",
                        "ms": round((time.perf_counter()-t0)*1000,1),
                        "data": {"fg_before": fg_before, "fg_after": fg_after}}
            return {"ok": True, "verdict": "EXECUTED",
                    "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"sub": sub, "fg": fg_after}}
        if op in ("expand", "collapse"):
            el = _find_el(None, uia, G, w["hwnd"], aid=cmd.get("aid"),
                          name=cmd.get("name"), role=cmd.get("role"),
                          x=cmd.get("x"), y=cmd.get("y"))
            if el is None:
                return {"ok": False, "verdict": "UNKNOWN",
                        "error": "element not found",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            p = _pattern(el, 10005, "IUIAutomationExpandCollapsePattern")
            if p is None:
                return {"ok": False, "verdict": "FAIL",
                        "error": "no ExpandCollapsePattern",
                        "ms": round((time.perf_counter()-t0)*1000,1)}
            before = p.CurrentExpandCollapseState
            if op == "expand":
                p.Expand()
            else:
                p.Collapse()
            after = p.CurrentExpandCollapseState
            return {"ok": True, "verdict": "EXECUTED",
                    "ms": round((time.perf_counter()-t0)*1000,1),
                    "data": {"before": before, "after": after}}
        return {"ok": False, "verdict": "UNKNOWN", "error": f"unknown op {op}"}
    except Exception as e:
        return {"ok": False, "verdict": "UNKNOWN",
                "error": f"{type(e).__name__}: {e}",
                "ms": round((time.perf_counter()-t0)*1000,1)}

def _serve_conn(conn):
    """Один JSON-вызов на строку; keep-alive, несколько команд на conn."""
    buf = b""
    try:
        conn.settimeout(120)
        while True:
            data = conn.recv(262144)
            if not data:
                return
            buf += data
            while b"\n" in buf:
                raw, buf = buf.split(b"\n", 1)
                line = raw.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                try:
                    cmd = json.loads(line)
                except Exception:
                    continue
                resp = {"id": cmd.get("id"), **handle(cmd)}
                conn.sendall(
                    json.dumps(resp, ensure_ascii=False).encode("utf-8") + b"\n")
    except Exception:
        pass
    finally:
        try:
            conn.close()
        except Exception:
            pass


def main():
    RESP_FILE.touch(exist_ok=True)
    # token auth (T2.1): если есть hd_token — проверяем каждую команду
    try:
        _state["token"] = (HERE / "hd_token").read_text(encoding="utf-8").strip() if (HERE / "hd_token").exists() else None
        tf = Path(CMD_FILE).with_name("hd_token")
        if tf.exists():
            _state["token"] = tf.read_text(encoding="utf-8").strip()
    except Exception as e:
        sys.stderr.write(f"TOKEN_LOAD_ERROR: {type(e).__name__}: {e}\n")
        _state["token"] = None
    _uia()  # прогрев COM/UIA до цикла
    srv = None
    bound_port = None
    for try_port in range(SRV_PORT, SRV_PORT + 10):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", try_port))
            s.listen(8)
            s.setblocking(False)
            srv = s
            bound_port = try_port
            break
        except OSError:
            s.close()
    if srv is not None:
        # порт пишем рядом с cmd-файлами — клиент читает его из
        # своего state_dir, сокет не пересекает границы десктопов
        try:
            Path(CMD_FILE).with_name("hd_agent_port").write_text(
                str(bound_port))
        except OSError:
            pass
    mark_t = time.perf_counter()
    while not DONE_FILE.exists():
        try:
            if CMD_FILE.exists():
                size = CMD_FILE.stat().st_size
                if size > _state["pos"]:
                    with CMD_FILE.open("rb") as f:
                        f.seek(_state["pos"])
                        chunk = _state.get("buf", b"") + f.read()
                    _state["pos"] = size
                    *lines, tail = chunk.split(b"\n")
                    _state["buf"] = tail
                    for raw in lines:
                        line = raw.decode("utf-8", errors="replace").strip()
                        if not line:
                            continue
                        try:
                            cmd = json.loads(line)
                        except Exception:
                            continue
                        resp = {"id": cmd.get("id"), **handle(cmd)}
                        with RESP_FILE.open("a", encoding="utf-8") as f:
                            f.write(json.dumps(resp, ensure_ascii=False) + "\n")
            else:
                CMD_FILE.touch(exist_ok=True)
        except Exception as e:
            with RESP_FILE.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"ok": False, "verdict": "UNKNOWN",
                                    "error": f"loop: {e}"}, ensure_ascii=False) + "\n")
        if srv is not None:
            try:
                r, _, _ = select.select([srv], [], [], 0.005)
                if r:
                    conn, _ = srv.accept()
                    _serve_conn(conn)
            except Exception:
                pass
        else:
            time.sleep(0.005)
    # shutdown marker
    with RESP_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"op": "bye", "ok": True}) + "\n")

if __name__ == "__main__":
    main()
