#!/usr/bin/env python
"""P0 EXPERIMENT: UIA Invoke/Value на hidden desktop — реальное действие?

Запускается НА hidden desktop через hd_launch.py. Сценарий:
  1. Chrome (temp-profile, --force-renderer-accessibility, webapp.html)
  2. UIA: Value.SetValue в #uname/#email
  3. UIA: Invoke на кнопке #create
  4. UIA read-back: таблица #users содержит новую строку
Вердикты: PASS/FAIL/UNKNOWN на каждый шаг + тайминги.
"""
import ctypes
import ctypes.wintypes as wt
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

u32 = ctypes.windll.user32
T0 = time.perf_counter()
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("hd_uia_act_result.json")
WEBAPP = Path(__file__).with_name("webapp.html").resolve()
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
log = []
def mark(name, **kw):
    log.append({"step": name, "ms": round((time.perf_counter()-T0)*1000,1), **kw})
def verdict(ok): return "PASS" if ok else "FAIL"

# ---------- 1. launch chrome on this (hidden) desktop ----------
prof = tempfile.mkdtemp(prefix="hd-chrome-")
url = "file:///" + str(WEBAPP).replace("\\", "/")
chrome = subprocess.Popen([
    CHROME, "--force-renderer-accessibility",
    "--user-data-dir=" + prof, "--no-first-run", "--no-default-browser-check",
    "--window-size=1000,750", url])
mark("launch_chrome", pid=chrome.pid, profile=prof, url=url)
time.sleep(5.0)

# ---------- 2. find chrome window (desktop-scoped EnumWindows) ----------
found = []
WNDENUM = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
def cb(hwnd, _):
    if not u32.IsWindowVisible(hwnd):
        return True
    n = u32.GetWindowTextLengthW(hwnd)
    if n == 0:
        return True
    buf = ctypes.create_unicode_buffer(n+1)
    u32.GetWindowTextW(hwnd, buf, n+1)
    found.append((int(hwnd), buf.value))
    return True
u32.EnumWindows(WNDENUM(cb), 0)
mark("enum_windows", windows=[t for _, t in found][:10])
hwnd = None
for h, t in found:
    if "Acme" in t or "Portal" in t:
        hwnd, title = h, t
        break
if hwnd is None:
    for h, t in found:
        if "Chrome" in t:
            hwnd, title = h, t
            break
mark("target", hwnd=hwnd, title=title if hwnd else None)
if not hwnd:
    OUT.write_text(json.dumps({"log": log, "verdict": "UNKNOWN",
                               "why": "no chrome window"}, ensure_ascii=False, indent=1))
    sys.exit(0)

# ---------- 3. UIA via comtypes (in-process, no powershell) ----------
import comtypes
import comtypes.client
comtypes.CoInitialize()
from comtypes import GUID
comtypes.client.GetModule(r"C:\Windows\System32\UIAutomationCore.dll")
import comtypes.gen.UIAutomationClient as G
uia = comtypes.CoCreateInstance(GUID("{ff48dba4-60ef-4201-aa87-54103eef594e}"),
                               interface=G.IUIAutomation)
root = uia.ElementFromHandle(hwnd)
mark("uia_root", wname=root.CurrentName)

P_AID = 30011
cr = uia.CreateCacheRequest()
for p in (30001, 30003, 30005, P_AID, 30022):
    cr.AddProperty(p)
cr.TreeScope = G.TreeScope.TreeScope_Element | G.TreeScope.TreeScope_Children
cr.AutomationElementMode = G.AutomationElementMode.AutomationElementMode_Full
arr = root.FindAllBuildCache(G.TreeScope.TreeScope_Descendants,
                             uia.CreateTrueCondition(), cr)
els = [arr.GetElement(i) for i in range(arr.Length)]
mark("uia_tree", elements=len(els))

def find_aid(aid):
    for e in els:
        try:
            if e.CachedAutomationId == aid:
                return e
        except Exception:
            pass
    return None

def find_name(sub):
    sub = sub.lower()
    for e in els:
        try:
            if sub in (e.CachedName or "").lower():
                return e
        except Exception:
            pass
    return None

# ---------- 4. ValuePattern.SetValue on #uname / #email ----------
results = {}
uname = find_aid("uname") or find_name("Username")
email = find_aid("email") or find_name("Email")
mark("find_fields", uname=bool(uname), email=bool(email))

def get_pattern(el, pid, iface_name):
    """GetCurrentPattern(pid) -> IUnknown -> QueryInterface(iface). None если нет."""
    try:
        unk = el.GetCurrentPattern(pid)
        return unk.QueryInterface(getattr(G, iface_name))
    except Exception:
        return None

VAL_PATS = {}
for tag, el in (("uname", uname), ("email", email)):
    if not el:
        results[tag] = "UNKNOWN:no element"
        continue
    t0 = time.perf_counter()
    try:
        pat = get_pattern(el, 10002, "IUIAutomationValuePattern")
        if pat is None:
            results[tag] = {"verdict": "FAIL", "err": "no ValuePattern"}
        else:
            want = "agent@test.dev" if tag == "email" else "agentuser"
            pat.SetValue(want)
            got = pat.CurrentValue
            ms = round((time.perf_counter()-t0)*1000, 1)
            results[tag] = {"verdict": verdict(got == want),
                            "got": got, "ms": ms}
    except Exception as e:
        results[tag] = {"verdict": "UNKNOWN", "err": f"{type(e).__name__}: {e}"}
    mark(f"setvalue_{tag}", **(results[tag] if isinstance(results[tag], dict) else {}))

# ---------- 5. InvokePattern on #create ----------
create = find_aid("create") or find_name("Create user")
mark("find_create", found=bool(create))
if create:
    t0 = time.perf_counter()
    ms = 0
    try:
        pat = get_pattern(create, 10000, "IUIAutomationInvokePattern")
        if pat is None:
            results["invoke"] = {"verdict": "FAIL", "err": "no InvokePattern"}
            mark("invoke_no_pattern")
        else:
            pat.Invoke()
            ms = round((time.perf_counter()-t0)*1000, 1)
            mark("invoke_create", ms=ms)
        time.sleep(1.5)
        # ---------- 6. independent read-back: users table ----------
        arr2 = root.FindAllBuildCache(G.TreeScope.TreeScope_Descendants,
                                      uia.CreateTrueCondition(), cr)
        els2 = [arr2.GetElement(i) for i in range(arr2.Length)]
        names = []
        for e in els2:
            try:
                nm = e.CachedName or ""
                if nm:
                    names.append(nm)
            except Exception:
                pass
        hit = any("agentuser" in n or "agent@test.dev" in n for n in names)
        results["invoke"] = {"verdict": verdict(hit),
                            "ms": ms,
                            "evidence": "user row in UIA table" if hit else "NOT FOUND in UIA",
                            "names_sample": names[:20]}
        mark("verify_create", hit=hit, ms=round((time.perf_counter()-t0)*1000,1))
    except Exception as e:
        results["invoke"] = {"verdict": "UNKNOWN",
                            "err": f"{type(e).__name__}: {e}"}
        mark("invoke_fail", err=str(e))
else:
    results["invoke"] = "UNKNOWN:no create element"

OUT.write_text(json.dumps({"log": log, "results": results,
                           "profile": prof}, ensure_ascii=False, indent=1),
               encoding="utf-8")
print(json.dumps({"done": True, "results": results}, ensure_ascii=False))
