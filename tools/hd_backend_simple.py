import sys, time, json, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core import computer_control as cc
from core import computer_control_uia as cuia
from core import msaa_perception as msaa

# Launch notepad
subprocess.Popen(["notepad.exe"])
time.sleep(3)

# Find notepad
nw = [w for w in cc.list_windows(visible_only=True) if "блокнот" in w["title"].lower() or "notepad" in w["title"].lower()]
if not nw:
    print(json.dumps({"error": "no notepad window"}))
    sys.exit(1)
hwnd = nw[0]["hwnd"]

results = []

# UIA
t0 = time.perf_counter()
try:
    r = cuia.capture(hwnd=hwnd, timeout_ms=5000)
    dt = round((time.perf_counter() - t0) * 1000, 1)
    nodes = r.get("raw_nodes", []) if r.get("ok") else []
    results.append({"backend": "uia-comtypes", "status": "OK" if r.get("ok") else "FAIL", "nodes": len(nodes), "latency_ms": dt})
except Exception as e:
    results.append({"backend": "uia-comtypes", "status": "EXCEPTION", "error": str(e), "nodes": 0, "latency_ms": round((time.perf_counter()-t0)*1000,1)})

# Win32
t0 = time.perf_counter()
try:
    from core import agent_view_win_fallback as fb
    snap = fb.read_win32(hwnd)
    children = snap.get("children", [])
    dt = round((time.perf_counter() - t0) * 1000, 1)
    results.append({"backend": "win32", "status": "OK", "nodes": len(children), "named": sum(1 for c in children if c.get("text")), "latency_ms": dt})
except Exception as e:
    results.append({"backend": "win32", "status": "EXCEPTION", "error": str(e), "nodes": 0, "latency_ms": round((time.perf_counter()-t0)*1000,1)})

# MSAA
t0 = time.perf_counter()
try:
    nodes = msaa.read_msaa(hwnd)
    dt = round((time.perf_counter() - t0) * 1000, 1)
    results.append({"backend": "msaa", "status": "OK", "nodes": len(nodes), "named": sum(1 for n in nodes if n.get("name")), "latency_ms": dt})
except Exception as e:
    results.append({"backend": "msaa", "status": "EXCEPTION", "error": str(e), "nodes": 0, "latency_ms": round((time.perf_counter()-t0)*1000,1)})

# OCR
t0 = time.perf_counter()
try:
    from core import windows_ocr as wo
    png = cc.screenshot_png(hwnd)
    words = wo.ocr_png(png) if png else []
    dt = round((time.perf_counter() - t0) * 1000, 1)
    results.append({"backend": "ocr", "status": "OK" if wo.ocr_available() else "UNAVAILABLE", "nodes": len(words), "latency_ms": dt})
except Exception as e:
    results.append({"backend": "ocr", "status": "EXCEPTION", "error": str(e), "nodes": 0, "latency_ms": round((time.perf_counter()-t0)*1000,1)})

matrix = {"schema": "hd-backend-matrix.v1", "fixture": "Notepad (hidden desktop)", "hwnd": hwnd, "results": results}
out_path = Path(__file__).resolve().parents[2] / "runs" / "computer-control" / "hd-backend-matrix.json"
out_path.parent.mkdir(parents=True, exist_ok=True)
out_path.write_text(json.dumps(matrix, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(matrix, ensure_ascii=False, indent=2))