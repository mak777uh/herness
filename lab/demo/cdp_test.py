#!/usr/bin/env python
"""CDP-клиент: действия в Chrome на hidden desktop через DevTools Protocol.

Usage: python -B cdp_test.py            — smoke: найти page target, evaluate 1+1
        python -B cdp_test.py scenario  — webapp-сценарий: fill+click+verify
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

import websocket

PORT = 9333
HERE = Path(__file__).resolve().parent
INFO = HERE / "hd_cdp_info.json"
_id = [0]

def http_json(path):
    with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", timeout=3) as r:
        return json.loads(r.read())

def page_target():
    for t in http_json("/json"):
        if t.get("type") == "page" and "webapp" in (t.get("url") or ""):
            return t
    for t in http_json("/json"):
        if t.get("type") == "page":
            return t
    return None

class CDP:
    def __init__(self, ws_url):
        self.ws = websocket.create_connection(ws_url, timeout=10)
        self.t0 = time.perf_counter()
    def cmd(self, method, params=None, timeout=10):
        _id[0] += 1
        mid = _id[0]
        self.ws.send(json.dumps({"id": mid, "method": method,
                                 "params": params or {}}))
        t0 = time.perf_counter()
        while time.perf_counter() - t0 < timeout:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == mid:
                return msg
        raise TimeoutError(method)
    def eval(self, expr):
        r = self.cmd("Runtime.evaluate", {
            "expression": expr, "returnByValue": True, "awaitPromise": True})
        res = r.get("result", {}).get("result", {})
        if "value" in res:
            return res["value"]
        return res
    def ms(self):
        return round((time.perf_counter() - self.t0) * 1000, 1)

def scenario(c):
    out = {}
    # 1) заполнить форму через DOM
    t0 = time.perf_counter()
    c.eval("""(() => {
        document.getElementById('uname').value='cdpuser';
        document.getElementById('email').value='cdp@test.dev';
        return [uname.value, email.value];
    })()""")
    out["fill_ms"] = round((time.perf_counter()-t0)*1000,1)
    # 2) клик Create через DOM .click() — это НЕ trusted, но для нашего
    #    webapp достаточно; отдельно проверим Input.dispatchMouseEvent
    t0 = time.perf_counter()
    c.eval("document.getElementById('create').click(); 'clicked'")
    out["click_ms"] = round((time.perf_counter()-t0)*1000,1)
    time.sleep(0.5)
    # 3) верификация: таблица содержит cdpuser
    t0 = time.perf_counter()
    rows = c.eval("""(() => {
        const t=document.getElementById('users');
        return t ? t.innerText : 'NO TABLE';
    })()""")
    out["verify_ms"] = round((time.perf_counter()-t0)*1000,1)
    out["table"] = rows
    out["verdict"] = "PASS" if "cdpuser" in str(rows) else "FAIL"
    return out

def main():
    t = page_target()
    if not t:
        print(json.dumps({"verdict": "UNKNOWN", "error": "no page target"}))
        sys.exit(2)
    print("target:", t["title"], t["url"][:80])
    c = CDP(t["webSocketDebuggerUrl"])
    if len(sys.argv) > 1 and sys.argv[1] == "scenario":
        print(json.dumps(scenario(c), ensure_ascii=False, indent=1))
    else:
        print("eval:", c.eval("1+1"), "ms:", c.ms())

if __name__ == "__main__":
    main()
