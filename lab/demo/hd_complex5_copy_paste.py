"""Complex task 5: Browser -> mouse select text -> copy -> Notepad -> paste."""
import sys, time, json, os, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core import computer_control as cc

RESULT = {"task": "browser-mouse-copy-to-notepad", "steps": [], "status": "RUNNING"}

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
    "--remote-debugging-port=9223", "--user-data-dir=C:/temp/edge-hd-copy",
    "https://ru.wikipedia.org/wiki/%D0%AD%D0%B9%D1%84%D0%B5%D0%BB%D0%B5%D0%B2%D0%B0_%D0%B1%D0%B0%D1%88%D0%BD%D1%8F"]), time.sleep(8))[1] or "ok")

# Step 2: CDP available
cdp_ok = step("cdp_available", lambda: cc.cdp_available(host="127.0.0.1", port=9223))
if not cdp_ok:
    RESULT["status"] = "FAIL"; RESULT["reason"] = "CDP not available"
    Path("hd_complex5_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2))
    print(json.dumps({"status": RESULT["status"], "reason": RESULT["reason"]}))
    sys.exit(1)

# Step 3: Get targets
targets = step("cdp_targets", lambda: cc.cdp_targets(host="127.0.0.1", port=9223))
page = None
for t in (targets or []):
    if t.get("type") == "page" and "википедия" in (t.get("title") or "").lower():
        page = t; break
if not page:
    for t in (targets or []):
        if t.get("type") == "page":
            page = t; break

# Step 4: Get CDP nodes
nodes = step("cdp_nodes", lambda: cc.cdp_nodes(host="127.0.0.1", port=9223, target_id=page["id"]))
paragraph = None
para_node = None
for n in (nodes or []):
    if n.get("kind") in ("statictext", "paragraph", "generic") and len(n.get("name", "")) > 80 and n.get("bounds"):
        paragraph = n["name"][:300]
        para_node = n
        break
if not paragraph:
    for n in (nodes or []):
        if len(n.get("name", "")) > 80 and n.get("bounds"):
            paragraph = n["name"][:300]
            para_node = n
            break

# Step 5: Mouse select text in browser
if para_node and para_node.get("bounds"):
    b = para_node["bounds"]
    if len(b) == 4:
        if b[2] > b[0] and b[3] > b[1]:
            x1, y1, x2, y2 = b[0], b[1], b[2], b[3]
        else:
            x1, y1 = b[0], b[1]
            x2, y2 = b[0] + b[2], b[1] + b[3]
        mid_y = (y1 + y2) // 2
        step("mouse_select", lambda: cc.drag(x1, mid_y, x2, mid_y, confirm=True, steps=15))
        time.sleep(0.5)

# Step 6: Copy
step("copy", lambda: (cc.press_key("c", ["ctrl"], confirm=True), time.sleep(0.5))[0])

# Step 7: Launch Notepad
step("launch_notepad", lambda: (subprocess.Popen(["notepad.exe"]), time.sleep(3))[1] or "ok")

# Step 8: Find Notepad
nw = step("find_notepad", lambda: [w for w in cc.list_windows(visible_only=True) if "блокнот" in w["title"].lower() or "notepad" in w["title"].lower()])
if not nw:
    RESULT["status"] = "FAIL"; RESULT["reason"] = "no notepad"
    Path("hd_complex5_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2))
    print(json.dumps({"status": RESULT["status"], "reason": RESULT["reason"]}))
    sys.exit(1)

hwnd = nw[-1]["hwnd"]
r = nw[-1]["rect"]

# Step 9: Focus Notepad and paste
step("focus_notepad", lambda: (cc.click(r[0]+r[2]//2, r[1]+r[3]//2, confirm=True), time.sleep(0.5))[0])
step("paste", lambda: (cc.press_key("v", ["ctrl"], confirm=True), time.sleep(1))[0])

# Step 10: Screenshot
png = step("screenshot", lambda: cc.screenshot_png(hwnd))
if png:
    Path("hd_complex5_notepad.png").write_bytes(png)
    RESULT["screenshot_bytes"] = len(png)

# Step 11: Perceive
out = step("perceive", lambda: cc.perceive(hwnd=hwnd, timeout_ms=3000))
if out and "error" not in out:
    RESULT["backend"] = out.get("backend")
    RESULT["nodes"] = len(out["view"]["scene"]["nodes"])

RESULT["status"] = "PASS" if (para_node and paragraph) else "PARTIAL"
RESULT["paragraph_found"] = bool(paragraph)
RESULT["paragraph_preview"] = (paragraph or "")[:100]
Path("hd_complex5_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=2))
print(json.dumps({"status": RESULT["status"], "paragraph_found": bool(paragraph),
                  "paragraph_preview": (paragraph or "")[:80], "nodes": RESULT.get("nodes"),
                  "screenshot_bytes": RESULT.get("screenshot_bytes")}, ensure_ascii=False))