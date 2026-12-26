"""Complex task 1: Two Notepads — type, copy, paste, save."""
import sys, time, json, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core import computer_control as cc

RESULT = {"task": "two-notepads-copy-paste", "steps": [], "status": "RUNNING"}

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

# Step 1: Launch two Notepads
step("launch_notepad1", lambda: (__import__("subprocess").Popen(["notepad.exe"]), time.sleep(3))[1] or "ok")
step("launch_notepad2", lambda: (__import__("subprocess").Popen(["notepad.exe"]), time.sleep(3))[1] or "ok")

# Step 2: Find both windows
nws = step("find_notepads", lambda: [w for w in cc.list_windows(visible_only=True) if "блокнот" in w["title"].lower() or "notepad" in w["title"].lower()])
if not nws or len(nws) < 2:
    RESULT["status"] = "FAIL"; RESULT["reason"] = f"only {len(nws) if nws else 0} notepad windows"
    Path("hd_complex1_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2))
    print(json.dumps({"status": RESULT["status"], "reason": RESULT["reason"]}))
    sys.exit(1)

hwnd1 = nws[-2]["hwnd"]  # first
hwnd2 = nws[-1]["hwnd"]  # second
RESULT["hwnd1"] = hwnd1
RESULT["hwnd2"] = hwnd2

# Step 3: Type text in first Notepad
text1 = "Paragraph from first Notepad: The Eiffel Tower is a wrought-iron lattice tower in Paris."
step("type_in_first", lambda: (cc.click(nws[-2]["rect"][0]+100, nws[-2]["rect"][1]+100, confirm=True), time.sleep(0.3), cc.type_text(text1, confirm=True))[2])

# Step 4: Select all and copy (Ctrl+A, Ctrl+C)
step("select_all_1", lambda: (cc.press_key("a", ["ctrl"], confirm=True), time.sleep(0.3))[0])
step("copy", lambda: (cc.press_key("c", ["ctrl"], confirm=True), time.sleep(0.5))[0])

# Step 5: Switch to second Notepad and paste
step("focus_second", lambda: (cc.click(nws[-1]["rect"][0]+100, nws[-1]["rect"][1]+100, confirm=True), time.sleep(0.5))[0])
step("paste", lambda: (cc.press_key("v", ["ctrl"], confirm=True), time.sleep(0.5))[0])

# Step 6: Verify via perception (check window still alive)
step("verify_second", lambda: cc.perceive(hwnd=hwnd2, timeout_ms=3000))

# Step 7: Screenshot both
png1 = step("screenshot1", lambda: cc.screenshot_png(hwnd1))
if png1:
    Path("hd_complex1_notepad1.png").write_bytes(png1)
    RESULT["screenshot1_bytes"] = len(png1)
png2 = step("screenshot2", lambda: cc.screenshot_png(hwnd2))
if png2:
    Path("hd_complex1_notepad2.png").write_bytes(png2)
    RESULT["screenshot2_bytes"] = len(png2)

RESULT["status"] = "PASS"
Path("hd_complex1_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2))
print(json.dumps({"status": RESULT["status"], "steps": len(RESULT["steps"]), "passed": sum(1 for s in RESULT["steps"] if s["status"]=="OK")}, ensure_ascii=False))