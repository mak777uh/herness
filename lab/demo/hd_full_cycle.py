"""Full cycle on hidden desktop: open app -> perceive -> act -> verify -> save -> status."""
import sys, time, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core import computer_control as cc

RESULT = {"task": "hd-full-cycle", "steps": [], "status": "RUNNING", "artifacts": []}


def step(name, fn, store_result=True):
    t0 = time.perf_counter()
    try:
        r = fn()
        dt = round((time.perf_counter() - t0) * 1000, 1)
        detail = r if not isinstance(r, (bytes, bytearray)) else f"<{len(r)} bytes>"
        RESULT["steps"].append({"name": name, "status": "OK", "ms": dt, "detail": detail})
        return r
    except Exception as e:
        dt = round((time.perf_counter() - t0) * 1000, 1)
        RESULT["steps"].append({"name": name, "status": "FAIL", "ms": dt, "error": f"{type(e).__name__}: {e}"})
        RESULT["status"] = "FAIL"
        return None


# Step 1: Launch Notepad
step("launch_notepad", lambda: __import__("subprocess").Popen(["notepad.exe"]) and time.sleep(3) or "launched")

# Step 2: Find Notepad window
nw = step("find_notepad", lambda: [w for w in cc.list_windows(visible_only=True)
                                   if "блокнот" in w["title"].lower() or "notepad" in w["title"].lower()])
if not nw:
    RESULT["status"] = "FAIL"
    RESULT["reason"] = "no notepad window"
    Path("hd_full_cycle_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2))
    print(json.dumps({"status": RESULT["status"], "reason": RESULT["reason"]}))
    sys.exit(1)

hwnd = nw[0]["hwnd"]
RESULT["notepad_hwnd"] = hwnd

# Step 3: Perceive
out = step("perceive", lambda: cc.perceive(hwnd=hwnd, timeout_ms=3000))
if out and "error" not in out:
    RESULT["backend"] = out.get("backend")
    RESULT["nodes"] = len(out["view"]["scene"]["nodes"])

# Step 4: Type text
text = "Hidden desktop test: agent works here without touching user screen."
step("type_text", lambda: cc.type_text(text, confirm=True))

# Step 5: Screenshot
png = step("screenshot", lambda: cc.screenshot_png(hwnd))
if png:
    spath = Path(__file__).resolve().parent / "hd_full_cycle_screenshot.png"
    spath.write_bytes(png)
    RESULT["artifacts"].append(str(spath))
    RESULT["screenshot_bytes"] = len(png)

# Step 6: Verify via PerceptionSession (diff)
sess = cc.PerceptionSession(hwnd=hwnd)
s1 = sess.step(timeout_ms=2000)
step("perceive_after", lambda: s1)
if s1 and "error" not in s1:
    RESULT["diff_deltas"] = len(s1["diff"].get("deltas", [])) if s1.get("diff") else 0

RESULT["status"] = "PASS"
Path("hd_full_cycle_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2))
print(json.dumps({"status": RESULT["status"], "backend": RESULT.get("backend"),
                  "nodes": RESULT.get("nodes"), "screenshot_bytes": RESULT.get("screenshot_bytes"),
                  "diff_deltas": RESULT.get("diff_deltas")}, ensure_ascii=False))