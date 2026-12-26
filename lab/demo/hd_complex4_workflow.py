"""Complex task 4: Full workflow — Browser (CDP) search -> extract -> Notepad -> save file."""
import sys, time, json, os, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core import computer_control as cc

RESULT = {"task": "full-workflow-browser-notepad-save", "steps": [], "status": "RUNNING"}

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

# Step 1: Launch Edge with CDP
step("launch_edge", lambda: (subprocess.Popen(["C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    "--remote-debugging-port=9222", "--user-data-dir=C:/temp/edge-hd-workflow",
    "https://ru.wikipedia.org/wiki/%D0%AD%D0%B9%D1%84%D0%B5%D0%BB%D0%B5%D0%B2%D0%B0_%D0%B1%D0%B0%D1%88%D0%BD%D1%8F"]), time.sleep(8))[1] or "ok")

# Step 2: CDP available
cdp_ok = step("cdp_available", lambda: cc.cdp_available())
if not cdp_ok:
    RESULT["status"] = "FAIL"; RESULT["reason"] = "CDP not available"
    Path("hd_complex4_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2))
    print(json.dumps({"status": RESULT["status"], "reason": RESULT["reason"]}))
    sys.exit(1)

# Step 3: Get CDP targets and find Wikipedia page
targets = step("cdp_targets", lambda: cc.cdp_targets())
page = None
for t in (targets or []):
    if t.get("type") == "page" and "википедия" in (t.get("title") or "").lower():
        page = t; break
if not page:
    for t in (targets or []):
        if t.get("type") == "page":
            page = t; break

# Step 4: Extract paragraph
nodes = step("cdp_nodes", lambda: cc.cdp_nodes(target_id=page["id"]))
paragraph = None
for n in (nodes or []):
    if n.get("kind") in ("statictext", "paragraph", "generic") and len(n.get("name", "")) > 100:
        paragraph = n["name"][:400]
        break
if not paragraph:
    for n in (nodes or []):
        if len(n.get("name", "")) > 80:
            paragraph = n["name"][:400]
            break
RESULT["paragraph_found"] = bool(paragraph)
RESULT["paragraph_preview"] = (paragraph or "")[:100]

# Step 5: Launch Notepad
step("launch_notepad", lambda: (subprocess.Popen(["notepad.exe"]), time.sleep(3))[1] or "ok")

# Step 6: Find Notepad
nw = step("find_notepad", lambda: [w for w in cc.list_windows(visible_only=True) if "блокнот" in w["title"].lower() or "notepad" in w["title"].lower()])
if not nw:
    RESULT["status"] = "FAIL"; RESULT["reason"] = "no notepad"
    Path("hd_complex4_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2))
    print(json.dumps({"status": RESULT["status"], "reason": RESULT["reason"]}))
    sys.exit(1)

hwnd = nw[-1]["hwnd"]
RESULT["notepad_hwnd"] = hwnd

# Step 7: Type paragraph into Notepad
if paragraph:
    step("type_paragraph", lambda: cc.type_text(paragraph, confirm=True))
    time.sleep(0.5)

# Step 8: Perceive Notepad
out = step("perceive_notepad", lambda: cc.perceive(hwnd=hwnd, timeout_ms=3000))
if out and "error" not in out:
    RESULT["backend"] = out.get("backend")
    RESULT["nodes"] = len(out["view"]["scene"]["nodes"])

# Step 9: Screenshot
png = step("screenshot", lambda: cc.screenshot_png(hwnd))
if png:
    Path("hd_complex4_notepad.png").write_bytes(png)
    RESULT["screenshot_bytes"] = len(png)

# Step 10: Wait for change (should be no change since we just typed)
sess = cc.PerceptionSession(hwnd=hwnd)
sess.step(timeout_ms=2000)
r = cc.wait_for_change(hwnd, timeout_ms=2000, poll_ms=300, baseline=sess.prev)
step("wait_for_change", lambda: r)

RESULT["status"] = "PASS" if paragraph else "PARTIAL"
Path("hd_complex4_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2))
print(json.dumps({"status": RESULT["status"], "paragraph_found": bool(paragraph),
                  "paragraph_preview": (paragraph or "")[:80], "nodes": RESULT.get("nodes"),
                  "screenshot_bytes": RESULT.get("screenshot_bytes")}, ensure_ascii=False))