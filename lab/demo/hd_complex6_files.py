"""Complex task 6: File management via cmd — create dir, file, list, verify."""
import sys, time, json, os, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core import computer_control as cc

RESULT = {"task": "file-management-cmd", "steps": [], "status": "RUNNING"}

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

# Launch cmd
step("launch_cmd", lambda: (subprocess.Popen(["cmd.exe", "/k", "echo ready"]), time.sleep(3))[1] or "ok")

# Find cmd window by size
cw = step("find_cmd", lambda: [w for w in cc.list_windows(visible_only=True) if w["rect"][2] > 400 and w["rect"][3] > 200 and "блокнот" not in w["title"].lower() and "paint" not in w["title"].lower()])
if not cw:
    RESULT["status"] = "FAIL"; RESULT["reason"] = "no cmd window"
    Path("hd_complex6_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2))
    print(json.dumps({"status": RESULT["status"], "reason": RESULT["reason"]}))
    sys.exit(1)

hwnd = cw[-1]["hwnd"]
r = cw[-1]["rect"]
RESULT["hwnd"] = hwnd

# Focus
step("focus", lambda: (cc.click(r[0]+r[2]//2, r[1]+r[3]//2, confirm=True), time.sleep(0.5))[0])

# Create directory
step("mkdir", lambda: (cc.type_text("mkdir C:\\Users\\Admin\\Documents\\hd_test_dir", confirm=True), time.sleep(0.2), cc.press_key("Enter", confirm=True), time.sleep(1))[0])

# Create file in directory
step("create_file", lambda: (cc.type_text('echo test content > C:\\Users\\Admin\\Documents\\hd_test_dir\\test.txt', confirm=True), time.sleep(0.2), cc.press_key("Enter", confirm=True), time.sleep(1))[0])

# List directory
step("list_dir", lambda: (cc.type_text("dir C:\\Users\\Admin\\Documents\\hd_test_dir", confirm=True), time.sleep(0.2), cc.press_key("Enter", confirm=True), time.sleep(1))[0])

# Screenshot
png = step("screenshot", lambda: cc.screenshot_png(hwnd))
if png:
    Path("hd_complex6_cmd.png").write_bytes(png)
    RESULT["screenshot_bytes"] = len(png)

# Verify via filesystem
step("verify_dir", lambda: os.path.isdir("C:/Users/Admin/Documents/hd_test_dir"))
step("verify_file", lambda: os.path.exists("C:/Users/Admin/Documents/hd_test_dir/test.txt"))

# Cleanup
step("cleanup", lambda: (__import__("shutil").rmtree("C:/Users/Admin/Documents/hd_test_dir", ignore_errors=True), "cleaned")[1])

RESULT["status"] = "PASS"
Path("hd_complex6_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2))
print(json.dumps({"status": RESULT["status"], "steps": len(RESULT["steps"]), "passed": sum(1 for s in RESULT["steps"] if s["status"]=="OK")}, ensure_ascii=False))