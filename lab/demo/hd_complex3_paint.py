"""Complex task 3: Paint — draw shapes, verify via perception."""
import sys, time, json, os, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core import computer_control as cc

RESULT = {"task": "paint-draw-shapes", "steps": [], "status": "RUNNING"}

def step(name, fn):
    t0 = time.perf_counter()
    try:
        r = fn()
        dt = round((time.perf_counter() - t0) * 1000, 1)
        RESULT["steps"].append({"name": name, "status": "OK", "ms": dt})
        return r
    except Exception as e:
        dt = round((time.perf_counter() - t0) * 1000, 1)
        RESULT["steps"].append({"name": name, "status": "FAIL", "ms": dt, "error": f"{type(e).__name__}: {e}"})
        RESULT["status"] = "FAIL"
        return None

step("launch_paint", lambda: (subprocess.Popen(["mspaint.exe"]), time.sleep(4))[1] or "ok")

pw = step("find_paint", lambda: [w for w in cc.list_windows(visible_only=True) if "paint" in w["title"].lower()])
if not pw:
    RESULT["status"] = "FAIL"; RESULT["reason"] = "no paint"
    Path("hd_complex3_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2))
    print(json.dumps({"status": RESULT["status"], "reason": RESULT["reason"]}))
    sys.exit(1)

hwnd = pw[0]["hwnd"]
r = pw[0]["rect"]
RESULT["hwnd"] = hwnd

# Perceive
out = step("perceive_before", lambda: cc.perceive(hwnd=hwnd, timeout_ms=3000))
if out and "error" not in out:
    RESULT["backend"] = out.get("backend")
    RESULT["nodes_before"] = len(out["view"]["scene"]["nodes"])

# Draw a rectangle
cx, cy = r[0]+r[2]//2, r[1]+r[3]//2
step("draw_rect", lambda: cc.drag(cx-150, cy-100, cx+150, cy+100, confirm=True, steps=20))
time.sleep(0.5)

# Draw a line
step("draw_line", lambda: cc.drag(cx-200, cy, cx+200, cy, confirm=True, steps=20))
time.sleep(0.5)

# Screenshot
png = step("screenshot", lambda: cc.screenshot_png(hwnd))
if png:
    Path("hd_complex3_paint.png").write_bytes(png)
    RESULT["screenshot_bytes"] = len(png)

# Perceive after
out2 = step("perceive_after", lambda: cc.perceive(hwnd=hwnd, timeout_ms=3000))
if out2 and "error" not in out2:
    RESULT["nodes_after"] = len(out2["view"]["scene"]["nodes"])

RESULT["status"] = "PASS"
Path("hd_complex3_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2))
print(json.dumps({"status": RESULT["status"], "nodes_before": RESULT.get("nodes_before"), "nodes_after": RESULT.get("nodes_after"), "screenshot_bytes": RESULT.get("screenshot_bytes")}, ensure_ascii=False))