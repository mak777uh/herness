#!/usr/bin/env python
"""Запуск Chrome с CDP на hidden desktop (одноразовый, выход сразу)."""
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

WEBAPP = Path(__file__).with_name("webapp.html").resolve()
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PORT = 9333
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("hd_cdp_info.json")

prof = tempfile.mkdtemp(prefix="hd-cdp-")
url = "file:///" + str(WEBAPP).replace("\\", "/")
p = subprocess.Popen([
    CHROME, "--force-renderer-accessibility",
    f"--remote-debugging-port={PORT}",
    "--user-data-dir=" + prof, "--no-first-run", "--no-default-browser-check",
    "--window-size=1000,750", url])
# ждём пока CDP поднимется
import urllib.request
for _ in range(50):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1) as r:
            info = json.loads(r.read())
        break
    except Exception:
        time.sleep(0.3)
else:
    info = {}
targets = []
try:
    with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json", timeout=2) as r:
        targets = json.loads(r.read())
except Exception:
    pass
OUT.write_text(json.dumps({"pid": p.pid, "profile": prof, "port": PORT,
                           "version": info, "targets": [
                               {"type": t.get("type"), "title": t.get("title"),
                                "url": t.get("url"), "ws": t.get("webSocketDebuggerUrl")}
                               for t in targets]}, ensure_ascii=False, indent=1),
               encoding="utf-8")
print(json.dumps({"launched": p.pid, "targets": len(targets)}))
