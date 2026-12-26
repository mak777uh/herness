"""Multi-task test on hidden desktop: Notepad, Paint, perception."""
import sys, time, json, os, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core import computer_control as cc

RESULTS = {"task": "multi-task", "tasks": [], "status": "RUNNING"}

def run_task(name, fn):
    t0 = time.perf_counter()
    try:
        r = fn()
        dt = round((time.perf_counter() - t0) * 1000, 1)
        RESULTS["tasks"].append({"name": name, "status": "PASS", "ms": dt, "detail": r})
    except Exception as e:
        dt = round((time.perf_counter() - t0) * 1000, 1)
        RESULTS["tasks"].append({"name": name, "status": "FAIL", "ms": dt, "error": f"{type(e).__name__}: {e}"})

# Task 1: Notepad - type text
def task1():
    subprocess.Popen(["notepad.exe"])
    time.sleep(3)
    nw = [w for w in cc.list_windows(visible_only=True) if "блокнот" in w["title"].lower() or "notepad" in w["title"].lower()]
    if not nw: raise RuntimeError("no notepad")
    hwnd = nw[-1]["hwnd"]
    cc.perceive(hwnd=hwnd, timeout_ms=3000)
    cc.type_text("Multi-task 1: Notepad typing test on hidden desktop.", confirm=True)
    time.sleep(0.5)
    png = cc.screenshot_png(hwnd)
    if png: Path("hd_multi_notepad.png").write_bytes(png)
    return {"typed": True, "screenshot": len(png) if png else 0}

run_task("notepad_type", task1)

# Task 2: Paint - draw a line
def task2():
    subprocess.Popen(["mspaint.exe"])
    time.sleep(4)
    pw = [w for w in cc.list_windows(visible_only=True) if "paint" in w["title"].lower()]
    if not pw: raise RuntimeError("no paint")
    hwnd = pw[0]["hwnd"]
    r = pw[0]["rect"]
    cc.perceive(hwnd=hwnd, timeout_ms=3000)
    cx, cy = r[0]+r[2]//2, r[1]+r[3]//2
    cc.drag(cx-100, cy-50, cx+100, cy+50, confirm=True, steps=20)
    time.sleep(0.5)
    png = cc.screenshot_png(hwnd)
    if png: Path("hd_multi_paint.png").write_bytes(png)
    return {"drawn": True, "screenshot": len(png) if png else 0}

run_task("paint_draw", task2)

# Task 3: Perception on multiple windows
def task3():
    wins = [w for w in cc.list_windows(visible_only=True) if w["rect"][2] > 200 and w["rect"][3] > 200]
    results = []
    for w in wins[:5]:
        out = cc.perceive(hwnd=w["hwnd"], timeout_ms=2000)
        backend = out.get("backend", "error") if "error" not in out else "ERROR"
        nodes = len(out["view"]["scene"]["nodes"]) if "view" in out else 0
        results.append({"title": w["title"][:25], "backend": backend, "nodes": nodes})
    return {"windows_tested": len(results), "results": results}

run_task("multi_perceive", task3)

# Task 4: Wait for change
def task4():
    wins = [w for w in cc.list_windows(visible_only=True) if "блокнот" in w["title"].lower() or "notepad" in w["title"].lower()]
    if not wins: raise RuntimeError("no notepad")
    hwnd = wins[0]["hwnd"]
    sess = cc.PerceptionSession(hwnd=hwnd)
    sess.step(timeout_ms=2000)
    # Move window to trigger change
    import ctypes
    u32 = ctypes.windll.user32
    u32.SetWindowPos(hwnd, 0, 200, 200, 800, 600, 0x0004 | 0x0010)
    time.sleep(0.3)
    r = cc.wait_for_change(hwnd, timeout_ms=3000, poll_ms=300, baseline=sess.prev)
    changed = isinstance(r.get("diff"), dict) and len(r.get("diff", {}).get("deltas", [])) > 0
    return {"changed": changed}

run_task("wait_for_change", task4)

passed = sum(1 for t in RESULTS["tasks"] if t["status"] == "PASS")
failed = sum(1 for t in RESULTS["tasks"] if t["status"] == "FAIL")
RESULTS["status"] = "PASS" if failed == 0 else "PARTIAL"
RESULTS["summary"] = {"passed": passed, "failed": failed, "total": len(RESULTS["tasks"])}
out_path = Path(__file__).resolve().parent / "hd_multi_task_result.json"
out_path.write_text(json.dumps(RESULTS, ensure_ascii=False, indent=2))
print(json.dumps({"status": RESULTS["status"], "summary": RESULTS["summary"]}, ensure_ascii=False))